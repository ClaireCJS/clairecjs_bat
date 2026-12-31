"""Shared interactive main integration through a fix and a second fresh scan."""
import unittest
import test_phase123_main_workflow as workflow


class MainConvergenceTests(unittest.TestCase):
    def test_new_finding_is_approved_and_fresh_scan_confirms_clean(self):
        finding = {"category": "missing_album_tracks", "path": "synthetic",
                   "severity": "ask_first", "code": "A", "message": "gap"}
        changed = workflow.decision(applied="A", decisions=[
            {"code": "A", "finding": finding, "applied": True, "error": None}])
        helper = workflow.InteractiveMainTests()
        status, output = helper.run_main(
            iter([workflow.report(), workflow.report([finding]), workflow.report()]),
            [workflow.decision(), changed])
        self.assertEqual(0, status)
        self.assertIn("AUDIT COMPLETE", output)
        self.assertIn("verification pass 2", output.lower())


if __name__ == "__main__":
    unittest.main()
