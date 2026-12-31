"""Exercise honest coverage messages in the shared interactive workflow."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import test_phase123_main_workflow as workflow


class CoverageStatusWorkflowTests(unittest.TestCase):
    def test_missing_tag_dependency_is_reported_as_unexamined(self):
        missing = {"severity": "problem", "category": "dependency_missing",
                   "path": ".", "message": "mutagen unavailable"}
        final = workflow.report([missing])
        final["mutagen_available"] = False
        final["check_coverage"] = {"audio_unexamined": 2}
        helper = workflow.InteractiveMainTests()
        status, output = helper.run_main(iter([workflow.report(), final]), [workflow.decision()])
        self.assertEqual(1, status)
        self.assertIn("not examined", output)
        self.assertIn("Mutagen unavailable", output)

    def test_enabled_silence_check_is_not_reported_as_disabled(self):
        flags = SimpleNamespace(embed_lyrics=False, find_cover=False, check_silence=True,
                                silence_threshold_seconds=1.0)
        helper = workflow.InteractiveMainTests()
        with patch.object(workflow.audit, "effective_behavior_flags", return_value=flags):
            status, output = helper.run_main(
                iter([workflow.report(), workflow.report()]), [workflow.decision()])
        self.assertEqual(0, status)
        self.assertNotIn("silence analysis (not enabled)", output)


if __name__ == "__main__":
    unittest.main()
