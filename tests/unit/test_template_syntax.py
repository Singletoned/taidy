"""Properties of template syntax detection."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from taidy.cli import Mode, has_template_syntax, process_files


class TestTemplateDispatch(unittest.TestCase):
    def test_html_templates_are_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            page = root / "page.html"
            base = root / "base.html"
            upper = root / "BASE2.HTML"
            jinja = root / "t.jinja.html"
            page.write_bytes(b"<p>plain</p>")
            base.write_bytes(b'{% extends "x.html" %}{% block a %}{% endblock %}')
            upper.write_bytes(b"{{ x }}")
            jinja.write_bytes(bytes([123, 37]))
            for mode in Mode:
                for target in (root, base):
                    with self.subTest(mode=mode, target=target):
                        with patch("taidy.cli.is_command_available", return_value=True), patch(
                            "taidy.cli.execute_batched_command", return_value=0
                        ) as execute, patch("taidy.cli.logger.warning") as warning:
                            result = process_files([str(target)], mode)
                        calls = [
                            call.args[1]
                            for call in execute.call_args_list
                            if call.args[0][0] == "prettier"
                        ]
                        self.assertFalse(
                            any(str(base) in files or str(jinja) in files for files in calls)
                        )
                        message = f"{base}: template syntax in .html; rename to .jinja.html or .j2"
                        self.assertIn(message, result.not_checked)
                        self.assertEqual(
                            sum(call.args == (message,) for call in warning.call_args_list), 1
                        )
                        self.assertEqual(result.exit_code, 0)
                        if target == root:
                            self.assertTrue(any(str(page) in files for files in calls))
                            self.assertNotIn(str(page), " ".join(result.not_checked))
                            self.assertIn(
                                f"{jinja}: no adapter for {mode.value}", result.not_checked
                            )
                            upper_message = (
                                f"{upper}: template syntax in .html; rename to .jinja.html or .j2"
                            )
                            self.assertIn(upper_message, result.not_checked)
                            self.assertEqual(
                                sum(
                                    call.args == (upper_message,) for call in warning.call_args_list
                                ),
                                1,
                            )
                        else:
                            self.assertFalse(
                                any(str(jinja) in entry for entry in result.not_checked)
                            )


class TestTemplateSyntax(unittest.TestCase):
    @given(st.binary(), st.data(), st.sampled_from([b"{%", b"{{"]))
    def test_inserted_marker(self, base, data, marker):
        pos = data.draw(st.integers(min_value=0, max_value=len(base)))
        self.assertTrue(has_template_syntax(base[:pos] + marker + base[pos:]))

    @given(st.binary())
    def test_no_open_brace(self, base):
        self.assertFalse(has_template_syntax(base.replace(b"{", b"")))

    def test_non_markers(self):
        for content in (b"{}", b"{ %", b"{", b"%}", b"{# note #}"):
            with self.subTest(content=content):
                self.assertFalse(has_template_syntax(content))
