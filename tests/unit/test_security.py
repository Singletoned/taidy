import unittest
from dataclasses import asdict
import json

from hypothesis import given, strategies as st

from taidy.security import Finding, ScanError, format_summary, report_to_json


text = st.text()
findings = st.builds(
    Finding, text, text, text, st.one_of(st.none(), st.integers(min_value=1)), text
)
errors = st.builds(ScanError, text, text, text)


class SecurityProperties(unittest.TestCase):
    @given(st.lists(findings), st.lists(errors))
    def test_summary_lines(self, found, failed):
        lines = format_summary(found, failed).splitlines()
        self.assertEqual(len(lines), len(found) + len(failed) + 1)
        self.assertEqual(lines[-1], f"{len(found)} findings, {len(failed)} errors")

    @given(st.lists(findings), st.lists(errors))
    def test_json_round_trip(self, found, failed):
        self.assertEqual(
            json.loads(report_to_json(found, failed)),
            {
                "findings": [asdict(item) for item in found],
                "errors": [asdict(item) for item in failed],
            },
        )
