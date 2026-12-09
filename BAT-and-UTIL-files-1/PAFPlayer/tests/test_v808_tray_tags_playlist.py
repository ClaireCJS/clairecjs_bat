import queue
import sys
import threading
import types
import unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import PAFPlayer as app
import PAFPlayer_tray_hover as hover
import PAFPlayer_track_details as details
from PAFPlayer_tray import TrayController
from PAFPlayer_remote_tray import RemoteServer

class TrayInfoTests(unittest.TestCase):
    def state(self):return {'track':{'path':'song.mp3','filename':'song.mp3'},'metadata':{'Artist':'Artist','Song':'Song'},'attribute_tags':['learned','best'],'attribute_status':'ready','playlist':'C:\\mp3\\lists\\crtl.m3u','playlist_track_count':6770}
    def test_facts_include_effective_tags_playlist_and_legacy_state(self):
        facts=hover.hover_facts(self.state());self.assertEqual('learned, best',facts['tags']);self.assertEqual('crtl.m3u · 6770 tracks',facts['playlist'])
        self.assertEqual('(none)',hover.hover_facts({'attribute_status':'ready'})['tags'])
        self.assertEqual('Loading…',hover.hover_facts({'attribute_status':'loading'})['tags'])
        self.assertIn('Unavailable',hover.hover_facts({})['tags'])
    def test_hover_paint_draws_both_fields_and_grows_for_long_tags(self):
        card=object.__new__(hover.HoverCard);card.art_size=196;card.facts=hover.hover_facts(self.state());card.bitmap=None
        drawn=[]
        user=types.SimpleNamespace(BeginPaint=lambda *a:1,EndPaint=lambda *a:None,FillRect=lambda *a:None,DrawTextW=lambda dc,text,*a:drawn.append(text))
        gdi=types.SimpleNamespace(CreateSolidBrush=lambda *a:1,DeleteObject=lambda *a:None,SetBkMode=lambda *a:None,SetTextColor=lambda *a:None)
        with mock.patch.object(hover,'_native',return_value=(user,None,gdi,None)):card._paint(1)
        self.assertIn('Tags: learned, best',drawn);self.assertIn('Playlist: crtl.m3u · 6770 tracks',drawn)
        before=card.card_height;card.facts['tags']='longtag, '*70;self.assertGreater(card.card_height,before)
    def test_compact_tooltip_includes_both_within_native_limit(self):
        runtime=types.SimpleNamespace(server=types.SimpleNamespace(snapshot=self.state),app=types.SimpleNamespace(PROGRAM_VERSION='V808'))
        tray=TrayController(runtime,types.SimpleNamespace(owns=lambda:True),click_window=.4)
        text=tray.tooltip_text()[:127];self.assertIn('Tags: learned, best',text);self.assertIn('Playlist: crtl.m3u',text)
    def server(self):
        server=object.__new__(app.PAFWebServer);server._lock=threading.RLock();server._state=self.state();server._current_audio=Path('song.mp3')
        server._state.update(playing=True,paused=False,speed=1.0);server._remote_track_signature=('artist','song');server._remote_lyric_timeline_revision=0;server._remote_event_sequence=0
        server._remote_notify_queue=queue.Queue();server._refresh_status_json_locked=mock.Mock();server.workflows=types.SimpleNamespace(instance=types.SimpleNamespace(identity='master'))
        return server
    def test_background_tags_push_once_and_stale_track_cannot_publish(self):
        server=self.server();self.assertTrue(server.publish_attribute_tags(Path('song.mp3'),['learned','best','favorite'],'ready'))
        self.assertEqual(1,server._remote_notify_queue.qsize())
        self.assertFalse(server.publish_attribute_tags(Path('old-song.mp3'),['stale'],'ready'))
        self.assertNotIn('stale',server._state['attribute_tags'])
        server.publish_attribute_tags(Path('song.mp3'),['learned','best','favorite'],'ready');self.assertEqual(1,server._remote_notify_queue.qsize())
        server.publish(playlist='new.m3u');self.assertEqual(2,server._remote_notify_queue.qsize())
    def test_remote_client_refreshes_on_tags_even_when_song_is_unchanged(self):
        server=RemoteServer('localhost:666');server.on_change=mock.Mock();states=[self.state(),dict(self.state(),attribute_tags=['learned','new'])]
        with mock.patch.object(server,'hello',side_effect=[('id',s) for s in states]):
            self.assertTrue(server.fetch_current_payload(force_payload=True));self.assertTrue(server.fetch_current_payload(force_payload=True))
        self.assertEqual(2,server.on_change.call_count);self.assertEqual(['learned','new'],server.snapshot()['attribute_tags'])
    def test_track_details_keep_media_tags_and_include_attributes_playlist(self):
        state=self.state();audio=Path('song.mp3');state['track']['path']=str(audio)
        owner=types.SimpleNamespace(current_audio=lambda:audio,snapshot=lambda:state)
        stat=types.SimpleNamespace(st_size=123,st_mtime=1000)
        with mock.patch.object(Path,'stat',return_value=stat),mock.patch.object(Path,'is_file',return_value=True),mock.patch.object(app,'load_lyrics',return_value=[]),mock.patch.object(app,'_find_timed_lyric_sidecar',return_value=Path('song.srt')),mock.patch.object(app,'ffprobe_executable',return_value=None),mock.patch.object(app,'complete_audio_tag_rows',return_value=[('ID3','artist','Artist')]):
            result=details.snapshot(owner,app)
        self.assertEqual(['learned','best'],result['attribute_tags']);self.assertEqual(state['playlist'],result['playlist']);self.assertEqual([('ID3','artist','Artist')],result['tags'])

if __name__=='__main__':unittest.main()
