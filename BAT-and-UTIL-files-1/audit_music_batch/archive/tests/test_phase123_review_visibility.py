"""Non-actionable phase-3 findings must be visible in interactive runs."""
import unittest
import test_phase123_main_workflow as workflow


class ReviewVisibilityTests(unittest.TestCase):
    def test_lyric_timing_problem_is_shown_not_merely_counted(self):
        finding = {"category": "lyric_sidecar_review", "path": "synthetic/song.lrc",
                   "severity": "problem", "message": "LRC timestamps go backwards."}
        helper = workflow.InteractiveMainTests()
        status, output = helper.run_main(
            iter([workflow.report([finding]), workflow.report([finding])]),
            [workflow.decision()])
        self.assertEqual(1, status)
        self.assertIn("LRC timestamps go backwards", output)
        self.assertIn("song.lrc", output)


if __name__ == "__main__":
    unittest.main()
