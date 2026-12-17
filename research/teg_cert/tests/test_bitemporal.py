import unittest
from bitemporal import FactVersion, query_fact, validate_versions

class BitemporalTests(unittest.TestCase):
    def setUp(self):
        self.original = FactVersion("r1", "facility.status", "open", 100, 200, 105)
        self.correction = FactVersion("r2", "facility.status", "closed", 100, 200, 130, ("r1",))

    def test_late_correction_does_not_rewrite_prior_as_of(self):
        before = query_fact([self.original, self.correction], key="facility.status", valid_time=150, as_of=120)
        after = query_fact([self.original, self.correction], key="facility.status", valid_time=150, as_of=140)
        self.assertEqual(before.value, "open")
        self.assertEqual(after.value, "closed")
        self.assertEqual(before.selected_record_id, "r1")
        self.assertEqual(after.selected_record_id, "r2")

    def test_non_overlapping_valid_time_keeps_old_fact(self):
        later = FactVersion("r3", "facility.status", "closed", 170, 200, 130, ("r1",))
        q = query_fact([self.original, later], key="facility.status", valid_time=150, as_of=140)
        self.assertEqual(q.value, "open")

    def test_conflict_fails_closed_without_supersession(self):
        contradictory = FactVersion("r2", "facility.status", "closed", 100, 200, 130)
        q = query_fact([self.original, contradictory], key="facility.status", valid_time=150, as_of=140)
        self.assertIsNone(q.value)
        self.assertIsNotNone(q.conflict)
        self.assertEqual(q.conflict.record_ids, ("r1", "r2"))

    def test_future_record_is_not_visible(self):
        q = query_fact([self.original], key="facility.status", valid_time=150, as_of=100)
        self.assertIsNone(q.value)

    def test_invalid_supersession_rejected(self):
        bad = FactVersion("r2", "facility.status", "closed", 100, 200, 104, ("r1",))
        errors = validate_versions([self.original, bad])
        self.assertTrue(any("non_forward_supersession" in e for e in errors))

    def test_cross_key_supersession_rejected(self):
        other = FactVersion("r2", "different.key", "closed", 100, 200, 130, ("r1",))
        errors = validate_versions([self.original, other])
        self.assertTrue(any("cross_key_supersession" in e for e in errors))

    def test_non_overlapping_supersession_rejected(self):
        later = FactVersion("r2", "facility.status", "closed", 250, 300, 130, ("r1",))
        errors = validate_versions([self.original, later])
        self.assertTrue(any("non_overlapping_supersession" in e for e in errors))

    def test_invalid_interval_rejected(self):
        bad = FactVersion("r2", "x", "v", 10, 10, 20)
        self.assertTrue(any("invalid_valid_interval" in e for e in validate_versions([bad])))

    def test_non_finite_query_rejected(self):
        with self.assertRaises(ValueError):
            query_fact([self.original], key="facility.status", valid_time=float("nan"), as_of=120)

if __name__ == "__main__":
    unittest.main()
