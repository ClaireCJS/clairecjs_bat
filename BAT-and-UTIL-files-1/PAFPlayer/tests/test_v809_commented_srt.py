import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import PAFPlayer
import PAFPlayer_srt_editor as editor

class CommentedSrtTests(unittest.TestCase):
    def test_header_comments_open_and_survive_save(self):
        source='# Generated metadata\n# Additional note\n\n1\n00:00:01,000 --> 00:00:02,000\nHello\n'
        cues=editor.parse_srt(source);self.assertEqual(1,len(cues));self.assertEqual('Hello',cues[0].text)
        self.assertEqual(source,editor.serialize_srt(cues,'\n'))
    def test_comments_between_cues_and_at_end_follow_cue_on_reorder(self):
        source='# Header\n1\n00:00:01,000 --> 00:00:02,000\nFirst\n\n# Before second\n\n2\n00:00:03,000 --> 00:00:04,000\nSecond\n\n# End\n'
        cues=editor.parse_srt(source);cues.reverse();result=editor.serialize_srt(cues,'\n')
        self.assertTrue(result.startswith('# Before second\n\n1\n'));self.assertIn('# Header\n\n2\n',result);self.assertTrue(result.endswith('# End\n'))
        self.assertEqual(['Second','First'],[c.text for c in editor.parse_srt(result)])
    def test_deleted_cue_keeps_comment_and_lyric_hash_line_is_not_a_comment(self):
        cues=editor.parse_srt('# Keep me\n\n1\n00:00:01,000 --> 00:00:02,000\n# sung lyric\n\n2\n00:00:03,000 --> 00:00:04,000\nOther\n')
        self.assertEqual('# sung lyric',cues[0].text)
        del cues[0];result=editor.serialize_srt(cues,'\n');self.assertIn('# Keep me',result);self.assertEqual('Other',editor.parse_srt(result)[0].text)
    def test_zero_length_repair_and_malformed_input_still_validate(self):
        source='# Header\n\n1\n00:00:01,000 --> 00:00:01,000\nFix me\n'
        cues=editor.parse_srt(source,allow_invalid_timing=True);self.assertTrue(cues[0].invalid_interval)
        with self.assertRaisesRegex(ValueError,'Cue 1 ends'):editor.parse_srt(source)
        with self.assertRaises(editor.CueValidationError):editor.serialize_srt(cues)
        with self.assertRaisesRegex(ValueError,'Cue 1 is malformed'):editor.parse_srt('# Header\n\n1\nbad timing\nText')
        cues[0].end=2;self.assertIn('# Header',editor.serialize_srt(cues))

if __name__=='__main__':unittest.main()
