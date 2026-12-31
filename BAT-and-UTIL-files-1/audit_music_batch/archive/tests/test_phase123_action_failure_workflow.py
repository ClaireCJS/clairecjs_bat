"""Failed interactive actions must remain visible and never be retried."""
import unittest
import test_phase123_main_workflow as workflow


class ActionFailureWorkflowTests(unittest.TestCase):
    def test_failed_action_prevents_clean_status(self):
        finding = {"category": "missing_album_tracks", "path": "synthetic",
                   "severity": "ask_first", "code": "A", "message": "gap"}
        failed = workflow.decision(failed="A", decisions=[
            {"code": "A", "finding": finding, "error": "synthetic failure"}])
        helper = workflow.InteractiveMainTests()
        status, output = helper.run_main(
            iter([workflow.report([finding]), workflow.report([finding])]), [failed])
        self.assertEqual(1, status)
        self.assertIn("not be retried automatically", output)
        self.assertIn("MORE WORK REMAINS", output)


if __name__ == "__main__":
    unittest.main()
