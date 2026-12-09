"""Real Tk layout and pointer feedback checks without playback or real media."""
import importlib.util
from pathlib import Path
import queue
import tkinter as tk
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('playlist804', ROOT/'src/PAFPlayer_playlist_window.py')
view=importlib.util.module_from_spec(spec);spec.loader.exec_module(view)

class LayoutDragTests(unittest.TestCase):
    def check_window(self, scaling):
        paths=tuple('C:/fixture/Track '+str(i)+'.mp3' for i in range(100))
        window=view.PlaylistWindow(lambda:(paths, paths[0]), {'.mp3'})
        real_tk,real_loop=tk.Tk,tk.Misc.mainloop
        failures=[];results=[]
        def factory(*a,**k):
            root=real_tk(*a,**k);root.tk.call('tk','scaling',scaling);return root
        def walk(widget):
            yield widget
            for child in widget.winfo_children():yield from walk(child)
        def check(root):
            try:
                widgets=list(walk(root));rows=next(w for w in widgets if isinstance(w,tk.Listbox))
                buttons=[w for w in widgets if isinstance(w,tk.Button)]
                self.assertEqual(4,len(buttons))
                for w in buttons:
                    self.assertTrue(w.winfo_ismapped());self.assertLessEqual(w.winfo_rooty()+w.winfo_height(), root.winfo_rooty()+root.winfo_height())
                self.assertGreaterEqual(rows.winfo_height(),4*20)
                # Force a smaller height: Tk's minimum still reserves the footer.
                root.geometry(str(root.winfo_width())+'x180');root.update()
                for w in buttons:self.assertLessEqual(w.winfo_rooty()+w.winfo_height(),root.winfo_rooty()+root.winfo_height())
                rows.selection_clear(0,'end');rows.selection_set(1,2)
                y1=rows.bbox(1)[1]+4;y3=rows.bbox(3)[1]+4
                rows.event_generate('<ButtonPress-1>',x=12,y=y1)
                rows.event_generate('<B1-Motion>',x=20,y=y3,state=256);root.update_idletasks()
                ghost=next(w for w in walk(root) if isinstance(w,tk.Label) and str(w.cget('text')).startswith('Moving '))
                self.assertTrue(ghost.winfo_ismapped());self.assertIn('2 track(s)',ghost.cget('text'));self.assertIn('Track 1',ghost.cget('text'))
                markers=[w for w in walk(root) if isinstance(w,tk.Frame) and w.cget('bg')=='#ffdf70']
                self.assertTrue(markers[0].winfo_ismapped())
                rows.event_generate('<ButtonRelease-1>',x=20,y=y3);root.update_idletasks()
                self.assertFalse(ghost.winfo_ismapped());self.assertFalse(markers[0].winfo_ismapped())
                self.assertEqual('move',window.events.get_nowait()[0])
                rows.event_generate('<ButtonPress-1>',x=12,y=y1)
                rows.event_generate('<B1-Motion>',x=20,y=y3,state=256)
                rows.event_generate('<ButtonRelease-1>',x=-4,y=y3)
                self.assertTrue(window.events.empty())
                results.append(scaling)
            except BaseException as e:failures.append(e)
            finally:window.commands.put('shutdown')
        def loop(root,*a,**k):root.after(100,lambda:check(root));return real_loop(root,*a,**k)
        with patch.object(tk,'Tk',factory),patch.object(tk.Misc,'mainloop',loop),patch.object(view,'metadata_display',side_effect=lambda p:(Path(p).name,'3:00')),patch.object(view,'metadata_extra',return_value={}):
            window._run_tk()
        if failures:raise failures[0]
        self.assertEqual([scaling],results)
        self.assertFalse(any(e[0]=='error' for e in list(window.events.queue)))
    def test_normal_scale(self):self.check_window(1.0)
    def test_large_scale(self):self.check_window(2.0)

if __name__=='__main__':unittest.main()
