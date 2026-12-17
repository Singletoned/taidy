import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st
from markdown_it import MarkdownIt

from taidy.cli import Mode, find_padded_code_spans, process_files


@st.composite
def documents(draw):
    word = st.text(alphabet="abc125", min_size=1, max_size=6)
    span = st.tuples(st.integers(1, 3), word, st.booleans())
    group = st.lists(span, min_size=1, max_size=4)
    entries = draw(
        st.lists(
            st.one_of(
                group, st.sampled_from(["\\`", "`open"]), st.sampled_from(["fence", "tilde"])
            ),
            min_size=1,
            max_size=12,
        )
    )
    lines = []
    doubled = []
    expected = []
    paragraphs = {}
    for entry in entries:
        if lines:
            lines.append("")
            doubled.append("")
        if isinstance(entry, str):
            if entry in ("fence", "tilde"):
                fence = "```" if entry == "fence" else "~~~"
                lines.extend([fence, "` padded `", fence])
                doubled.extend([fence, "` padded `", fence])
            else:
                lines.append(entry)
                doubled.append(entry)
            continue
        number = len(lines) + 1
        parts = []
        doubled_parts = []
        contents = []
        for size, text, padded in entry:
            ticks = "`" * size
            content = f" {text} " if padded else text
            parts.append(ticks + content + ticks)
            doubled_parts.append(ticks + (f"  {text}  " if padded else text) + ticks)
            contents.append(text)
            if padded:
                expected.append(number)
        lines.append(" x ".join(parts))
        doubled.append(" x ".join(doubled_parts))
        paragraphs[number] = contents
    return "\n".join(lines), "\n".join(doubled), expected, paragraphs


class CodeSpanPaddingTests(unittest.TestCase):
    @given(documents())
    def test_matches_commonmark(self, document):
        text, _, expected, paragraphs = document
        tokens = MarkdownIt("commonmark").parse(text)
        actual = {
            token.map[0] + 1: [
                child.content for child in token.children if child.type == "code_inline"
            ]
            for token in tokens
            if token.type == "inline" and token.map[0] + 1 in paragraphs
        }
        self.assertEqual(actual, paragraphs)
        self.assertEqual(find_padded_code_spans(text), expected)

    @given(documents())
    def test_doubling_clears(self, document):
        _, doubled, _, _ = document
        self.assertEqual(find_padded_code_spans(doubled), [])

    def test_adjacent_spans(self):
        self.assertEqual(find_padded_code_spans("How about `5` x `2`?"), [])

    def test_escaped_first_tick_of_run(self):
        self.assertEqual(find_padded_code_spans("\\`` x `"), [1])

    def test_process_files_warns(self):
        with tempfile.TemporaryDirectory() as directory, patch(
            "taidy.cli.is_command_available", return_value=True
        ), patch("taidy.cli.execute_batched_command", return_value=0) as execute:
            for suffix, dry, conflict in [
                (".md", False, False),
                (".py", False, False),
                (".md", True, False),
                (".md", False, True),
            ]:
                path = Path(directory) / ("test" + suffix)
                path.write_text(
                    "first\nsecond\n` a `\nfourth\n` b `\n" + ("<<<<<<< HEAD\n" if conflict else "")
                )
                with redirect_stderr(StringIO()) as stderr:
                    result = process_files([str(path)], Mode.FORMAT, dry_run=dry)
                warning = (
                    f"{path}:3: 2 code span(s) will lose padding when formatted "
                    "(CommonMark trims one space from each end); double the spaces to keep it\n"
                )
                if suffix == ".md" and not dry and not conflict:
                    self.assertEqual(stderr.getvalue(), warning)
                    self.assertEqual(result.exit_code, 0)
                    self.assertTrue(execute.called)
                else:
                    self.assertNotIn("code span(s)", stderr.getvalue())
