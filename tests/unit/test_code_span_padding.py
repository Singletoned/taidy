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
    word = st.text(alphabet="abcXYZ125", min_size=1, max_size=6)
    content = st.lists(word, min_size=1, max_size=3).map(" ".join)
    span = st.tuples(st.integers(1, 3), content, st.integers(0, 2))
    separator = st.text(alphabet="abcXYZ125 ", min_size=1, max_size=8)
    group = st.tuples(
        st.just("spans"),
        st.lists(span, min_size=1, max_size=4),
        st.lists(separator, min_size=3, max_size=3),
    )
    fence_line = st.one_of(
        st.text(alphabet="abcXYZ125 ", min_size=1, max_size=20),
        content.map(lambda text: f"` {text} `"),
        content.map(lambda text: f"``  {text}  ``"),
    )
    fence = st.tuples(
        st.just("fence"),
        st.sampled_from(["```", "~~~"]),
        st.lists(fence_line, min_size=1, max_size=4),
    )
    entries = draw(
        st.lists(
            st.one_of(group, st.tuples(st.just("plain"), st.sampled_from(["\\`", "`open"])), fence),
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
        if entry[0] == "fence":
            _, delimiter, body = entry
            lines.extend([delimiter, *body, delimiter])
            doubled.extend([delimiter, *body, delimiter])
            continue
        if entry[0] == "plain":
            lines.append(entry[1])
            doubled.append(entry[1])
            continue
        _, spans, separators = entry
        number = len(lines) + 1
        parts = []
        doubled_parts = []
        contents = []
        for index, (size, text, padding) in enumerate(spans):
            if index:
                parts.append(separators[index - 1])
                doubled_parts.append(separators[index - 1])
            ticks = "`" * size
            content = " " * padding + text + " " * padding
            doubled_content = f"  {text}  " if padding == 1 else content
            parts.append(ticks + content + ticks)
            doubled_parts.append(ticks + doubled_content + ticks)
            contents.append(f" {text} " if padding == 2 else text)
            if padding == 1:
                expected.append(number)
        lines.append("".join(parts))
        doubled.append("".join(doubled_parts))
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
        ), patch("taidy.cli._mdformat_on_path_has_plugins", return_value=True), patch(
            "taidy.cli.execute_batched_command", return_value=0
        ) as execute:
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
