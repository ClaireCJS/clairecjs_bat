"""Focused tests for fleet presentation, media timelines, and title/face controls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import unittest
from unittest.mock import patch,MagicMock
from types import SimpleNamespace
from datetime import datetime,timedelta,timezone
import tempfile,json,struct,zlib,ast,math
import PAFPlayer_title_throb as throb
import PAFPlayer_browser_timeline as timeline
import PAFPlayer_stackchan_launch as face
import PAFPlayer_waveshare_panel as panel
import PAFPlayer_waveshare_fleet as fleet

class ControlTests(unittest.TestCase):
 def test_forty_distinct_bounded_curves_and_persistence(self):
  self.assertEqual(len(throb.catalog()),40)
  curves=[]
  for mode in range(40):
   samples=tuple(round(throb.wave(mode,i/137,73),6) for i in range(137))
   self.assertTrue(all(math.isfinite(v) and 0<=v<=1 for v in samples));curves.append(samples)
  self.assertEqual(len(set(curves)),40)
  settings=throb.settings_from_persisted({'ArtistThrobType':999,'SongThrobDepth':-2})
  self.assertEqual(settings['artist_throb_type'],39);self.assertEqual(settings['song_throb_depth'],0)
  self.assertEqual(throb.settings_from_persisted(throb.persisted_snapshot(settings)),settings)
  self.assertEqual(throb.catalog()[1]['controls'],[])
 def test_browser_pause_seek_rate_and_title_matching(self):
  now=datetime(2026,12,29,tzinfo=timezone.utc)
  t=SimpleNamespace(start_time=timedelta(),end_time=timedelta(seconds=100),position=timedelta(seconds=20),last_updated_time=now-timedelta(seconds=2))
  self.assertEqual(timeline.timeline_snapshot(t,True,1.5,now)['position_seconds'],23)
  self.assertEqual(timeline.timeline_snapshot(t,False,1.5,now)['position_seconds'],20)
  t.position=timedelta(seconds=5);self.assertEqual(timeline.timeline_snapshot(t,True,1,now)['position_seconds'],7)
  t.end_time=timedelta();self.assertIsNone(timeline.timeline_snapshot(t,True,1,now))
  self.assertTrue(timeline.title_matches('A browser video title','A browser video title - YouTube'))
  self.assertFalse(timeline.title_matches('cat','cat another video'))
 def test_face_aliases_select_latest_and_reuse_process(self):
  self.assertEqual(face.ALIASES,{'robot','stackchan','chan','sc'})
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'overlay-env-1.1.0/Scripts').mkdir(parents=True)
   (root/'overlay-env-1.1.0/Scripts/pythonw.exe').touch()
   for version in ('1.3.9','1.4.7'):(root/('StackChan-Lyrics-v'+version+'.pyw')).touch()
   process=MagicMock();process.pid=123;process.poll.return_value=None
   factory=MagicMock(return_value=process)
   with patch.object(face,'_process',None):
    self.assertTrue(face.launch_face(roots=[root],process_factory=factory,window_finder=lambda:None)['launched'])
    self.assertFalse(face.launch_face(roots=[root],process_factory=factory,window_finder=lambda:None)['launched'])
   args=factory.call_args.args[0];self.assertTrue(args[1].endswith('v1.4.7.pyw'));self.assertNotIn('--robot',args)
 def test_rgb565_png_pixels_and_bounds(self):
  png=panel.framebuffer_png(struct.pack('<HH',0xf800,0x001f),2,1)
  self.assertTrue(png.startswith(b'\x89PNG'))
  pos=8;payload=b''
  while pos<len(png):
   n=struct.unpack('>I',png[pos:pos+4])[0];kind=png[pos+4:pos+8];data=png[pos+8:pos+8+n]
   if kind==b'IDAT':payload+=data
   pos+=n+12
  self.assertEqual(zlib.decompress(payload),bytes([0,255,0,0,0,0,255]))
  with self.assertRaises(ValueError):panel.framebuffer_png(b'bad')
 def test_firmware_pin_version_and_boot_reason_log(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);image=root/'candidate.bin';image.write_bytes(b'\xe9test')
   f=fleet.Fleet(image,'1.0.55','192.168.87.72',['192.168.87.100'],root/'logs',36663)
   response=MagicMock();response.__enter__.return_value.read.return_value=b'{"accepted":true}'
   with patch.object(fleet.urllib.request,'urlopen',return_value=response) as opened:
    result=f.action('192.168.87.100','update','1.0.55')
    self.assertEqual(result['target_version'],'1.0.55')
    self.assertEqual(opened.call_args.args[0].get_header('X-paf-firmware-port'),'36663')
   original=f.firmware_for('192.168.87.100');f.image=b'new'
   self.assertEqual(f.firmware_for('192.168.87.100'),original)
   with self.assertRaises(ValueError):f.action('192.168.87.100','update','1.0.54')
   state={'ip':'192.168.87.100','id':'test','version':'1.0.55','boot_count':2,'uptime_ms':10,'boot_reason':'Waiting for PAFPlayer failed 100 consecutive tries'}
   f.note_boot(state,{});f.note_boot(state,{})
   records=list((root/'logs').glob('*.jsonl'));self.assertEqual(len(records),1)
   lines=records[0].read_text(encoding='utf-8').splitlines();self.assertEqual(len(lines),1)
   self.assertIn('100 consecutive tries',json.loads(lines[0])['message'])
 def test_root_syntax_and_new_modules_bundled(self):
  root=Path(__file__).resolve().parents[1];s=(root/'PAFPlayer.py').read_text(encoding='utf-8-sig');tree=ast.parse(s)
  values={}
  for node in tree.body:
   if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Subscript) and isinstance(node.targets[0].value,ast.Name) and node.targets[0].value.id=='_PAF_BUNDLED_SOURCES':
    values[ast.literal_eval(node.targets[0].slice)]=ast.literal_eval(node.value)
  for key in ('waveshare_panel','waveshare_fleet','title_throb','stackchan_launch','browser_timeline','youtube_frames'):
   name='PAFPlayer_'+key;self.assertEqual(values[name],(root/'src'/f'{name}.py').read_text(encoding='utf-8-sig'))
  self.assertIn('<details class="group" id="waveshareFrameSection">',s)
  self.assertIn("event.source===frame.contentWindow",s)
  n=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='_global_config_runtime_settings')
  env={'load_player_settings':lambda:{},'title_throb_snapshot':throb.persisted_snapshot,'TITLE_THROB_SETTINGS':throb.settings_from_persisted({}),'WAVESHARE_TIMING':{'waveshare_lyric_advance_ms':0},'PLAYER_SETTING_DEFAULTS':throb.persisted_snapshot(throb.settings_from_persisted({}))}
  exec(compile(ast.Module(body=[n],type_ignores=[]),'root','exec'),env)
  self.assertEqual(env['_global_config_runtime_settings'](None),{})
  self.assertEqual(env['_global_config_runtime_settings']({'artist_throb_type':10})['ArtistThrobType'],10)

if __name__=='__main__':unittest.main()
