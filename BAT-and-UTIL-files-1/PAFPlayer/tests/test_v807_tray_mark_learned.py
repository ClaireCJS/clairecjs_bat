"""Tray learned requests execute only through the main player's action queue."""
import ast
from pathlib import Path
import queue
import sys
import time
import types
import unittest
from unittest import mock
from urllib.parse import parse_qs,urlsplit
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import PAFPlayer as app
import PAFPlayer_remote_tray as remote
from PAFPlayer_tray import TrayController

class LearnedTrayTests(unittest.TestCase):
    def test_local_menu_and_owner_queue(self):
        server=types.SimpleNamespace(current_audio=lambda:Path('song.mp3'),enqueue_action=mock.Mock(return_value=True))
        runtime=types.SimpleNamespace(server=server,app=types.SimpleNamespace(MARK_SONG_LEARNED=app.MARK_SONG_LEARNED))
        instance=types.SimpleNamespace(owns=lambda:True)
        tray=TrayController(runtime,instance,click_window=.4)
        with mock.patch.object(tray,'full_info_tooltip_enabled',return_value=False),mock.patch.object(app.os,'startfile') as editor:
            item=next(i for i in tray.menu_items({}) if i[2]=='mark_learned');self.assertTrue(item[3])
            self.assertEqual(len(tray.menu_items({})),len(set(i[0] for i in tray.menu_items({}))))
            self.assertTrue(tray.dispatch('mark_learned'));server.enqueue_action.assert_called_once_with(app.MARK_SONG_LEARNED);editor.assert_not_called()
            instance.owns=lambda:False;self.assertFalse(tray.dispatch('mark_learned'))
            instance.owns=lambda:True;server.current_audio=lambda:None
            self.assertFalse(tray.dispatch('mark_learned'));self.assertFalse(next(i for i in tray.menu_items({}) if i[2]=='mark_learned')[3])
    def test_remote_menu_dispatch_only_enqueues_network_command(self):
        tree=ast.parse((ROOT/'src/PAFPlayer_remote_tray.py').read_text(encoding='utf-8'))
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name=='RemoteTrayController')
        server=types.SimpleNamespace(connected=True,owner_identity='official')
        commands=queue.Queue();ns=dict(vars(remote));ns.update(TrayController=TrayController,server=server,commands=commands)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'remote controller','exec'),ns)
        tray=object.__new__(ns['RemoteTrayController']);tray._closing=False;tray._machine=None
        with mock.patch.object(app.os,'startfile') as editor:
            state={'version':'V807','track':{'path':'server:/song.mp3'}}
            self.assertTrue(next(i for i in tray.menu_items(state) if i[2]=='mark_learned')[3])
            self.assertTrue(tray.dispatch('mark_learned'));action,epoch,identity=commands.get_nowait()
            self.assertEqual(('mark_learned','official'),(action,identity));self.assertAlmostEqual(time.time(),epoch,delta=2);editor.assert_not_called()
            state['version']='V806';self.assertFalse(next(i for i in tray.menu_items(state) if i[2]=='mark_learned')[3])
            server.connected=False;self.assertFalse(tray.dispatch('mark_learned'));self.assertTrue(commands.empty())
    def test_remote_transport_preserves_verified_owner(self):
        server=remote.RemoteServer('localhost:666');server.connected=True;server.owner_identity='master'
        with mock.patch.object(server,'json',return_value={'accepted':True}) as request:
            self.assertTrue(server.command('mark_learned',123,'master'))
            query=parse_qs(urlsplit(request.call_args.args[0]).query)
            self.assertEqual(['mark_learned'],query['action']);self.assertEqual(['master'],query['identity'])
            self.assertFalse(server.command('mark_learned',123,'old-owner'));self.assertEqual(1,request.call_count)
    def test_server_route_queues_learned_only_for_official_identity(self):
        tree=ast.parse((ROOT/'PAFPlayer.py').read_text(encoding='utf-8-sig'))
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.If) and isinstance(n.test,ast.Compare) and any(isinstance(v,ast.Constant) and v.value=='/api/remote-tray/action' for v in n.test.comparators))
        fn=ast.parse('def route(self,owner,query,path): pass').body[0];fn.body=[node];ast.fix_missing_locations(fn)
        ns=dict(vars(app));exec(compile(ast.Module(body=[fn],type_ignores=[]),'remote route','exec'),ns)
        owner=types.SimpleNamespace(workflows=types.SimpleNamespace(instance=types.SimpleNamespace(owns=lambda:True,identity='master')),enqueue_action=mock.Mock(return_value=True))
        handler=types.SimpleNamespace(_json=mock.Mock())
        with mock.patch.object(app.os,'startfile') as editor:
            ns['route'](handler,owner,'action=mark_learned&identity=master','/api/remote-tray/action')
            owner.enqueue_action.assert_called_once_with(app.MARK_SONG_LEARNED);editor.assert_not_called()
            ns['route'](handler,owner,'action=mark_learned&identity=stale','/api/remote-tray/action')
            self.assertEqual(409,handler._json.call_args.args[0]);self.assertEqual(1,owner.enqueue_action.call_count)

if __name__=='__main__':unittest.main()
