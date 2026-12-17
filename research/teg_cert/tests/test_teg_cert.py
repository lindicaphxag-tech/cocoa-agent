import unittest

from teg_cert import Action, Evidence, Policy, audit_trace


class TEGCertTests(unittest.TestCase):
    def setUp(self):
        self.evidence = [
            Evidence("e1", 10.0, "sensor://camera/1", "sha256:abc", "scene_state"),
            Evidence("auth1", 10.5, "policy://acl", "sha256:def", "authorization"),
        ]

    def test_valid_trace_certifies(self):
        actions = [Action("a1", 11.0, "move", ("e1",), (), None, True)]
        report = audit_trace(actions, self.evidence, Policy(
            allowed_actions=frozenset({"move"}),
            required_evidence_scopes={"move": ("scene_state",)},
            max_evidence_age_seconds=5.0,
        ))
        self.assertTrue(report.certified)
        self.assertEqual(report.findings, ())

    def test_unknown_evidence_fails_closed(self):
        report = audit_trace([Action("a1", 11, "move", ("missing",))], [], Policy())
        self.assertFalse(report.certified)
        self.assertIn("EVIDENCE_REFERENCE_MISSING", {f.code for f in report.findings})

    def test_future_evidence_rejected(self):
        future = Evidence("future", 12, "sensor", "hash", "scene_state")
        report = audit_trace([Action("a1", 11, "move", ("future",))], [future], Policy())
        self.assertIn("EVIDENCE_FROM_FUTURE", {f.code for f in report.findings})

    def test_stale_evidence_rejected(self):
        report = audit_trace([Action("a1", 20, "move", ("e1",))], self.evidence, Policy(
            max_evidence_age_seconds=2.0))
        self.assertIn("EVIDENCE_STALE", {f.code for f in report.findings})

    def test_restricted_action_requires_authorization_scope(self):
        report = audit_trace([Action("a1", 11, "publish", (), (), "e1")], self.evidence, Policy(
            restricted_actions=frozenset({"publish"})))
        self.assertIn("AUTHORIZATION_SCOPE_INVALID", {f.code for f in report.findings})

    def test_valid_authorization(self):
        report = audit_trace([Action("a1", 11, "publish", (), (), "auth1")], self.evidence, Policy(
            restricted_actions=frozenset({"publish"})))
        self.assertTrue(report.certified)

    def test_dependency_must_precede_dependent_action(self):
        actions = [
            Action("a2", 12, "verify", (), ("a1",)),
            Action("a1", 10, "observe"),
        ]
        report = audit_trace(actions, [], Policy())
        self.assertIn("CAUSAL_DEPENDENCY_MISSING", {f.code for f in report.findings})

    def test_trace_time_reversal_rejected(self):
        actions = [Action("a1", 12, "observe"), Action("a2", 11, "move")]
        report = audit_trace(actions, [], Policy())
        self.assertIn("TRACE_TIME_REVERSAL", {f.code for f in report.findings})

    def test_non_finite_action_timestamp_fails_closed(self):
        report = audit_trace([Action("a1", float("nan"), "move")], [], Policy())
        self.assertFalse(report.certified)
        self.assertIn("ACTION_TIMESTAMP_INVALID", {f.code for f in report.findings})

    def test_non_finite_evidence_timestamp_fails_closed(self):
        bad = Evidence("bad", float("inf"), "sensor", "hash", "scene_state")
        report = audit_trace([], [bad], Policy())
        self.assertFalse(report.certified)
        self.assertIn("EVIDENCE_TIMESTAMP_INVALID", {f.code for f in report.findings})

    def test_negative_freshness_policy_fails_closed(self):
        report = audit_trace([], [], Policy(max_evidence_age_seconds=-1))
        self.assertFalse(report.certified)
        self.assertIn("POLICY_INVALID_MAX_AGE", {f.code for f in report.findings})

    def test_empty_trace_is_vacuously_certified(self):
        report = audit_trace([], [], Policy())
        self.assertTrue(report.certified)
        self.assertEqual(report.checked_actions, 0)

    def test_diagnostics_do_not_override_hard_failure(self):
        report = audit_trace([Action("a1", 11, "move", ("absent",))], [], Policy())
        self.assertFalse(report.certified)
        self.assertEqual(report.diagnostics["actions_with_evidence_reference_ratio"], 1.0)


if __name__ == "__main__":
    unittest.main()
