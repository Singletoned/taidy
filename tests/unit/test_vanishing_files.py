import unittest

from hypothesis import given, strategies as st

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
