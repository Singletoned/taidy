import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from taidy.cli import Mode, discover_files_in_directory, find_conflict_marker_lines, process_files

MARKERS = [c * 7 for c in "<|>"]
SAFE_TEXT = st.text(
    alphabet=st.characters(blacklist_characters="<>|\r\n", blacklist_categories=("Cs",))
)
MARKER_TEXT = st.text(
    alphabet=st.characters(blacklist_characters="\r\n", blacklist_categories=("Cs",))
)
NEAR_MISSES = ["=" * 7, "=" * 7 + " x"] + [
    value
    for c in "<|>"
    for value in (
        c * 6,
        c * 8,
        " " + c * 7,
        "\t" + c * 7,
        c * 7 + "x",
        c * 7 + "\t",
        c * 7 + "\r\r",
        "x\r" + c * 7,
    )
]
LINES = st.one_of(
    st.tuples(
        st.just(True),
        st.sampled_from(MARKERS).flatmap(
            lambda marker: st.one_of(
                st.just(marker), MARKER_TEXT.map(lambda text: marker + " " + text)
            )
        ),
    ),
    st.tuples(st.just(False), st.one_of(SAFE_TEXT, st.sampled_from(NEAR_MISSES))),
)


class ConflictMarkerTests(unittest.TestCase):
    @given(st.lists(st.tuples(LINES, st.sampled_from(["\n", "\r\n"]))), st.booleans())
    def test_marker_positions(self, lines, final_newline):
        parts = [line + ending for (_, line), ending in lines]
        if parts and not final_newline:
            parts[-1] = lines[-1][0][1]
        expected = [i for i, ((marker, _), _) in enumerate(lines, 1) if marker]
        self.assertEqual(find_conflict_marker_lines("".join(parts).encode()), expected)

    @given(st.binary())
    def test_arbitrary_bytes(self, content):
        self.assertIsInstance(find_conflict_marker_lines(content), list)

    @given(
        st.lists(
            st.tuples(
                st.sampled_from([".py", ".flibble"]), st.lists(LINES, min_size=1, max_size=5)
            ),
            min_size=1,
            max_size=5,
        ),
        st.sampled_from(list(Mode)),
    )
    def test_preflight(self, files, mode):
        with tempfile.TemporaryDirectory() as directory, patch(
            "taidy.cli.is_command_available", return_value=True
        ), patch("taidy.cli.execute_batched_command", return_value=0) as execute, redirect_stderr(
            StringIO()
        ):
            paths = []
            expected = []
            for index, (suffix, lines) in enumerate(files):
                path = str(Path(directory) / (str(index) + suffix))
                paths.append(path)
                Path(path).write_text("\n".join(line for _, line in lines), encoding="utf-8")
                expected.extend(
                    f"{path}:{number}: conflict marker"
                    for number, (marker, _) in enumerate(lines, 1)
                    if marker
                )
            result = process_files(paths, mode)
            self.assertEqual(result.errors, expected)
            if expected:
                self.assertEqual(result.exit_code, 1)
                execute.assert_not_called()
            elif any(path.endswith(".py") for path in paths):
                self.assertTrue(execute.called)

    def test_dry_run(self):
        with tempfile.TemporaryDirectory() as directory, patch(
            "taidy.cli.is_command_available", return_value=True
        ), redirect_stderr(StringIO()) as stderr:
            path = Path(directory) / "a.py"
            path.write_text("<" * 7 + " HEAD\n")
            self.assertEqual(process_files([str(path)], Mode.LINT, dry_run=True).exit_code, 0)
            self.assertEqual(stderr.getvalue(), "")

    def test_directory(self):
        with tempfile.TemporaryDirectory() as directory, patch(
            "taidy.cli.is_command_available", return_value=True
        ), patch("taidy.cli.execute_batched_command", return_value=0), redirect_stderr(StringIO()):
            path = Path(directory) / "sub" / "a.py"
            path.parent.mkdir()
            path.write_text("first\n" + "<" * 7 + " HEAD\n")
            discovered = discover_files_in_directory(directory)
            result = process_files([directory], Mode.LINT)
            self.assertEqual(result.errors, [f"{discovered[0]}:2: conflict marker"])
