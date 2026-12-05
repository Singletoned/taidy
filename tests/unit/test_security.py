import json
import unittest
from dataclasses import asdict

from hypothesis import given
from hypothesis import strategies as st

from taidy.security import Finding, ScanError, format_summary, parse_bandit_report, report_to_json

text = st.text()
findings = st.builds(
    Finding, text, text, text, st.one_of(st.none(), st.integers(min_value=1)), text
)
errors = st.builds(ScanError, text, text, text)
result = st.fixed_dictionaries(
    {
        "filename": st.text(),
        "line_number": st.integers(min_value=1),
        "test_id": st.text(),
        "issue_text": st.text(),
        "issue_severity": st.text(),
    }
)
error = st.fixed_dictionaries({"filename": st.text(), "reason": st.text(), "extra": st.text()})


class TestBanditParser(unittest.TestCase):
    @given(st.lists(result, max_size=20), st.lists(error, max_size=5))
    def test_mapping(self, results, errors):
        found, failed = parse_bandit_report({"results": results, "errors": errors})
        self.assertEqual(
            found,
            [
                Finding("bandit", r["test_id"], r["filename"], r["line_number"], r["issue_text"])
                for r in results
            ],
        )
        self.assertEqual(failed, [ScanError("bandit", e["filename"], e["reason"]) for e in errors])

    @given(
        st.lists(result, min_size=1, max_size=20),
        st.lists(error, min_size=1, max_size=5),
        st.data(),
        st.sampled_from(
            [
                ("top", "results"),
                ("top", "errors"),
                ("result", "filename"),
                ("result", "line_number"),
                ("result", "test_id"),
                ("result", "issue_text"),
                ("error", "filename"),
                ("error", "reason"),
            ]
        ),
    )
    def test_missing_key(self, results, errors, data, removed):
        report = {"results": results, "errors": errors}
        scope, key = removed
        if scope == "top":
            del report[key]
        else:
            entries = results if scope == "result" else errors
            del entries[data.draw(st.integers(min_value=0, max_value=len(entries) - 1))][key]
        with self.assertRaisesRegex(ValueError, key):
            parse_bandit_report(report)

    @given(
        st.lists(
            st.builds(
                Finding,
                *([st.text(alphabet="a\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029")] * 3),
                st.one_of(st.none(), st.integers(min_value=1)),
                st.text(alphabet="a\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029"),
            ),
            max_size=20,
        ),
        st.lists(
            st.builds(
                ScanError, *([st.text(alphabet="a\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029")] * 3)
            ),
            max_size=5,
        ),
    )
    def test_summary_line_breaks(self, findings, errors):
        lines = format_summary(findings, errors).splitlines()
        self.assertEqual(len(lines), len(findings) + len(errors) + 1)
        self.assertEqual(lines[-1], f"{len(findings)} findings, {len(errors)} errors")


class SecurityProperties(unittest.TestCase):
    def test_summary_format(self):
        self.assertEqual(
            format_summary(
                [
                    Finding("bandit", "B307", "./app.py", 3, "Use of eval"),
                    Finding("pip-audit", "PYSEC-1", "uv.lock", None, "msg"),
                ],
                [ScanError("bandit", "broken.py", "parse error")],
            ),
            "./app.py:3: bandit B307 Use of eval\n"
            "uv.lock: pip-audit PYSEC-1 msg\n"
            "broken.py: bandit could not scan: parse error\n"
            "2 findings, 1 errors",
        )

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
