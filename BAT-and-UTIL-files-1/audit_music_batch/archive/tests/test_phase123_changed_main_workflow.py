"""Changed finding details flow through the shared interactive main loop."""
import unittest
import test_phase123_main_workflow as workflow


class ChangedMainWorkflowTests(unittest.TestCase):
    def test_changed_url_is_offered_after_prior_decline(self):
        old = {"category": "url_comment", "path": "song.flac", "code": "A",
               "severity": "safe_fix", "message": "URL comment",
               "details": {"url": "https://example.com/one"}}
        new = {"category": "url_comment", "path": "song.flac", "code": "B",
               "severity": "safe_fix", "message": "URL comment",
               "details": {"url": "https://example.com/two"}}
        first = workflow.decision(skipped="A", decisions=[
            {"code": "A", "finding": old, "skipped": True, "error": None}])
        second = workflow.decision(skipped="B", decisions=[
            {"code": "B", "finding": new, "skipped": True, "error": None}])
        helper = workflow.InteractiveMainTests()
        status, output = helper.run_main(
            iter([workflow.report([old]), workflow.report([new])]), [first, second])
        self.assertEqual(1, status)
        self.assertIn("1 newly actionable findings need review", output)
        self.assertIn("MORE WORK REMAINS", output)


if __name__ == "__main__":
    unittest.main()
