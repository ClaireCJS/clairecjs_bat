"""Exercise the actual Pillow renderer without starting Tk or playback."""
import ast
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import PAFPlayer as app

class WrapTests(unittest.TestCase):
    def test_balances_at_word_boundaries(self):
        lines=app.balanced_floating_lyric_lines('one two three four five',14,len)
        self.assertEqual('one two three four five',' '.join(lines))
        self.assertEqual(2,len(lines));self.assertEqual(4,abs(len(lines[0])-len(lines[1])))  # closest possible word-boundary split
    def test_only_overlong_words_split_and_clusters_stay_intact(self):
        text='hi 👩‍👩‍👧‍👦👩‍👩‍👧‍👦 end'
        measure=lambda value:len(app.karaoke_display_clusters(value))*10
        lines=app.balanced_floating_lyric_lines(text,15,measure)
        self.assertEqual(text.replace(' ',''),''.join(lines).replace(' ',''))
        self.assertTrue(all(not line.startswith('\u200d') and not line.endswith('\u200d') for line in lines))
    def test_large_cue_is_bounded(self):
        text=' '.join(['word']*200)
        lines=app.balanced_floating_lyric_lines(text,30,len)
        self.assertEqual(text,' '.join(lines));self.assertTrue(all(len(line)<=30 for line in lines))

class RendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names={'build_floating_lyric_mask','resolve_artwork_pillow_font','resolve_artwork_pillow_emoji_font','_pillow_char_is_emojiish','_pillow_font_for_run','_pillow_mixed_font_runs','_pillow_render_runs','_pillow_run_advance','_pillow_mixed_text_width','_pillow_font_metrics','_pillow_mixed_line_metrics','_pillow_draw_mixed_line','_pillow_draw_colored_emoji_runs'}
        nodes=[n for n in ast.walk(ast.parse((ROOT/'PAFPlayer.py').read_text(encoding='utf-8-sig'))) if isinstance(n,ast.FunctionDef) and n.name in names]
        cls.ns=dict(vars(app));cls.ns['karaoke_shadow_size']=lambda target:0.04
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'floating renderer','exec'),cls.ns)
    def setUp(self):self.ns['state']={'floating_autosize':True}
    def render(self,text,w=1824,h=640):
        result=self.ns['build_floating_lyric_mask'](w,h,text)
        mask,origin=result[0:2]
        self.assertLessEqual(mask.width+origin[0],w);self.assertLessEqual(mask.height+origin[1],h)
        self.assertIsNotNone(mask.getbbox())
        return result
    def test_screenshot_line_uses_large_balanced_two_rows(self):
        text='I’m gonna, I’m gonna bleed you out';r=self.render(text)
        lines=r[3].splitlines();self.assertEqual(2,len(lines));self.assertEqual(text,' '.join(lines));self.assertGreaterEqual(r[4].size,160)
        from PIL import ImageDraw,Image
        draw=ImageDraw.Draw(Image.new('L',(8,8)))
        widths=[self.ns['_pillow_mixed_text_width'](draw,line,r[4],r[5]) for line in lines]
        self.assertGreater(min(widths)/max(widths),0.65)
    def test_short_cue_remains_one_row(self):self.assertEqual('Hello',self.render('Hello')[3])
    def test_emoji_solutions_and_manual_size(self):
        self.ns['state'].update(floating_teeny_solutions=True,lyric_solutions_floating=[('👑','crown')],floating_solution_above=True,popup_color_emoji_enabled=True)
        self.render('We demand it by the 👑')
        self.ns['state'].update(floating_autosize=False,floating_font_scale=0.5)
        r=self.render('I’m gonna, I’m gonna bleed you out');self.assertEqual(90,r[4].size)
    def test_narrow_tall_and_wide_short_boxes(self):
        for width,height in [(500,700),(1800,200)]:self.render('I’m gonna, I’m gonna bleed you out',width,height)

if __name__=='__main__':unittest.main()
