"""Properties of template syntax detection."""

import unittest

from hypothesis import given, strategies as st

from taidy.cli import has_template_syntax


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
