import unittest

from hypothesis import given
from hypothesis import strategies as st

from taidy.cli import compare_snapshots


class SnapshotTests(unittest.TestCase):
    @given(
        st.dictionaries(
            st.text(),
            st.tuples(st.one_of(st.none(), st.binary()), st.one_of(st.none(), st.binary())),
        )
    )
    def test_compare_snapshots(self, pairs):
        before = {key: pair[0] for key, pair in pairs.items()}
        after = {key: pair[1] for key, pair in pairs.items()}
        changed, vanished = compare_snapshots(before, after)
        self.assertFalse(changed & vanished)
        self.assertLessEqual(changed | vanished, set(pairs))
        self.assertEqual(vanished, {key for key in pairs if after[key] is None})
        self.assertEqual(
            changed, {key for key in pairs if after[key] is not None and after[key] != before[key]}
        )


class VanishingTests(unittest.TestCase):
    @given(
        st.integers(min_value=1, max_value=5),
        st.sets(st.integers(0, 4)),
        st.sets(st.integers(0, 4)),
    )
    def test_format_and_lint(self, count, rewrite, delete):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from taidy.cli import Mode, process_files

        with tempfile.TemporaryDirectory() as directory:
            files = [str(Path(directory) / f"{i}.yml") for i in range(count)]
            for file in files:
                Path(file).write_bytes(b"original")
            rewritten = {files[i] for i in rewrite if i < count}
            deleted = {files[i] for i in delete if i < count}
            calls = []

            def execute(signature, batch):
                calls.append((signature, list(batch)))
                if len(calls) == 1:
                    for file in rewritten:
                        Path(file).write_bytes(b"changed")
                    for file in deleted:
                        Path(file).unlink()
                return 0

            with patch("taidy.cli.is_command_available", return_value=True), patch(
                "taidy.cli.execute_batched_command", side_effect=execute
            ):
                result = process_files(files, Mode.BOTH)
            self.assertEqual(result.exit_code, 0)
            self.assertEqual(
                set(result.not_checked), {f"{f}: disappeared during the run" for f in deleted}
            )
            self.assertEqual(len(result.not_checked), len(deleted))
            lint = [batch for signature, batch in calls if "--write" not in signature[1]]
            formats = [batch for signature, batch in calls if "--write" in signature[1]]
            self.assertEqual(set().union(*map(set, lint)), set(files) - deleted)
            self.assertTrue((rewritten - deleted) <= set().union(*map(set, formats[1:])))

    def test_retries_and_scan(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from taidy.cli import Mode, process_files

        for mode, only_one, fail_always, missing_scan in [
            (Mode.FORMAT, False, False, False),
            (Mode.FORMAT, True, False, False),
            (Mode.FORMAT, False, True, False),
            (Mode.LINT, False, False, False),
            (Mode.LINT, False, False, True),
        ]:
            with self.subTest(
                mode=mode, only_one=only_one, fail_always=fail_always, missing_scan=missing_scan
            ), tempfile.TemporaryDirectory() as directory:
                a, b = (str(Path(directory) / name) for name in ("a.yml", "b.yml"))
                Path(a).write_text("a")
                if not missing_scan and not only_one:
                    Path(b).write_text("b")
                missing = a if only_one else b
                calls = []

                def execute(
                    signature,
                    batch,
                    calls=calls,
                    missing_scan=missing_scan,
                    missing=missing,
                    fail_always=fail_always,
                ):
                    calls.append(list(batch))
                    if len(calls) == 1 and not missing_scan:
                        Path(missing).unlink()
                        return 1
                    return int(fail_always)

                files = [directory] if missing_scan else ([a] if only_one else [a, b])
                with patch("taidy.cli.is_command_available", return_value=True), patch(
                    "taidy.cli.execute_batched_command", side_effect=execute
                ), patch("taidy.cli.discover_files_in_directory", return_value=[a, b]):
                    result = process_files(files, mode)
                self.assertEqual(result.exit_code, int(fail_always))
                self.assertEqual(result.not_checked, [f"{missing}: disappeared during the run"])
                if fail_always:
                    self.assertIn("prettier failed with exit code 1", result.errors)
                if only_one:
                    self.assertEqual(len(calls), 1)
                elif missing_scan:
                    self.assertEqual(calls, [[a]])
                else:
                    self.assertEqual(calls[1], [a])
