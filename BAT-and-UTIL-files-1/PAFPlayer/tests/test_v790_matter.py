"""Isolated Matter tests. Set PAF_MATTER_INTEGRATION_TEST=1 for real Node tests."""
import hashlib
import io
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock
import urllib.error
import zipfile

import PAFPlayer as app
import PAFPlayer_matter as matter

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'tests/runs'/('v790-matter-'+str(time.time_ns()))


def runtime(root, paused=False):
    owner = app.PAFWebServer.__new__(app.PAFWebServer)
    owner._lock = threading.RLock()
    owner._transport_actions = queue.Queue(); owner._actions = queue.Queue(maxsize=64)
    owner._coalesced_actions = {}; owner._latest_seek_action = None
    song = root/'song with spaces ♫.wav'
    owner.current_audio = lambda: song
    owner.snapshot = lambda: {'playing':True,'paused':paused,'volume':40,'shuffle_mode':1}
    return SimpleNamespace(app=app,server=owner,instance=SimpleNamespace(owns=lambda:True),
                           note_external_activity=mock.Mock(),lock=threading.RLock())


class MatterTests(unittest.TestCase):
    def manager(self):
        root = RUN/self._testMethodName
        root.mkdir(parents=True,exist_ok=True)
        manager = matter.Manager(runtime(root),root)
        manager.assets()
        return manager

    def test_disabled_has_no_download_node_or_threads(self):
        root = RUN/self._testMethodName
        with mock.patch.object(matter.subprocess,'Popen') as spawn, mock.patch.object(matter.urllib.request,'urlopen') as network:
            manager = matter.Manager(runtime(root),root)
            manager.activate()
            self.assertFalse(manager.status()['enabled'])
            self.assertIsNone(manager.worker)
            self.assertFalse(root.exists())
            spawn.assert_not_called(); network.assert_not_called()

    def test_all_default_commands_reach_real_player_action_queue(self):
        manager = self.manager()
        for identity, command, value, expected in [
            ('playback','play',True,app.WEB_PLAY),('playback','pause',False,app.WEB_PAUSE),
            ('next','next',True,app.NEXT_FILE),('previous','previous',True,app.PREVIOUS_FILE),
            ('stop','stop',True,app.WEB_STOP),('toggle','toggle',True,app.PAUSE_TOGGLE),
            ('volume','volume',35,app.WEB_SET_PREFIX+'volume:35'),
            ('mute','mute',True,app.WEB_SET_PREFIX+'volume:0'),
            ('mute','unmute',False,app.WEB_SET_PREFIX+'volume:40'),
            ('shuffle','shuffle_on',True,app.WEB_SET_PREFIX+'shuffle_mode:1'),
            ('shuffle','shuffle_off',False,app.WEB_SET_PREFIX+'shuffle_mode:0'),
            ('louder','volume_up',True,app.VOLUME_UP_5),('quieter','volume_down',True,app.VOLUME_DOWN_5),
        ]:
            self.assertTrue(manager.dispatch(identity,command,value))
            self.assertEqual(expected,manager.runtime.server.pop_action())

    def test_unknown_commands_and_non_numeric_remote_values_rejected(self):
        manager = self.manager()
        for identity,command,value in [('next','volume',35),('missing','next',True),('volume','volume','& calc'),('volume','volume',True),('volume','volume',float('nan'))]:
            with self.assertRaises(ValueError): manager.dispatch(identity,command,value)
        self.assertIsNone(manager.runtime.server.pop_action())

    def test_favorites_and_ratings_are_private_persistent_preferences(self):
        manager = self.manager()
        manager.dispatch('favorite','favorite_on',True)
        manager.dispatch('rating','rating',80)
        again = matter.Manager(manager.runtime,manager.root)
        self.assertEqual({'favorite':True,'rating':4},again.song_record())
        self.assertEqual(80,again.player_state()['rating'])
        self.assertTrue((manager.private/'song-preferences.json').is_file())

    def test_identity_survives_restarts_and_moving_directory(self):
        manager = self.manager()
        settings = manager.settings()
        again = matter.Manager(manager.runtime,manager.root)
        self.assertEqual(settings,again.settings())
        self.assertNotIn('manual',again.status())
        self.assertNotIn('passcode',again.status())
        self.assertTrue((manager.private/'identity.json').is_file())
        relocated = manager.root.with_name(manager.root.name+' moved ♫')
        shutil.copytree(manager.root,relocated)
        moved = matter.Manager(manager.runtime,relocated)
        self.assertEqual(settings,moved.settings())

    def test_external_execution_opt_in_and_fixed_numeric_argv(self):
        manager = self.manager()
        config = manager.commands()
        config['external_commands']['custom'] = {'argv':[str(Path(os.sys.executable)),'-c','pass','{value}']}
        config['endpoints'].append({'id':'custom','name':'Custom','kind':'level','command':'custom','on':'play','off':'pause'})
        matter.write_json(manager.private/'commands.json',config)
        with mock.patch.object(matter.subprocess,'run') as run:
            with self.assertRaises(ValueError): manager.dispatch('custom','custom',50)
            run.assert_not_called()
        config['external_commands_enabled'] = True
        matter.write_json(manager.private/'commands.json',config)
        with mock.patch.object(matter.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as run:
            manager.dispatch('custom','custom',35)
            self.assertEqual('35',run.call_args.args[0][-1])
            self.assertNotIn('shell',run.call_args.kwargs)
            with self.assertRaises(ValueError): manager.dispatch('custom','custom','35 & calc')

    def test_lock_prevents_duplicate_owner_and_recovers_after_close(self):
        manager = self.manager(); first = matter.FileLock(manager.private/'bridge.lock').acquire()
        try:
            with self.assertRaises(RuntimeError): matter.FileLock(manager.private/'bridge.lock').acquire()
        finally: first.close()
        with matter.FileLock(manager.private/'bridge.lock'): pass

    def test_download_integrity_failure_preserves_failed_archive_for_retry(self):
        manager = self.manager(); provision = matter.Provisioner(manager.root)
        destination = manager.root/'runtime/node/test.zip'
        response = io.BytesIO(b'bad download'); response.headers={'Content-Length':'12'}
        with mock.patch.object(matter.urllib.request,'urlopen',return_value=response):
            with self.assertRaises(ValueError): provision.download('https://nodejs.org/test.zip',destination,'0'*64)
        self.assertFalse(destination.exists())
        self.assertEqual(1,len(list(destination.parent.glob('*.interrupted'))))
        response = io.BytesIO(b'good download'); response.headers={'Content-Length':'13'}
        expected = hashlib.sha256(b'good download').hexdigest()
        with mock.patch.object(matter.urllib.request,'urlopen',return_value=response): provision.download('https://nodejs.org/test.zip',destination,expected)
        with mock.patch.object(matter.urllib.request,'urlopen') as network:
            provision.download('https://nodejs.org/test.zip',destination,expected);network.assert_not_called()

    def test_ready_install_does_not_run_npm_or_network_again(self):
        manager = self.manager(); provision = matter.Provisioner(manager.root)
        with mock.patch.object(provision,'ready',return_value=True), mock.patch.object(matter.subprocess,'run') as run, mock.patch.object(matter.urllib.request,'urlopen') as network:
            provision.install();run.assert_not_called();network.assert_not_called()

    def test_cancel_install_terminates_only_its_npm_child(self):
        manager=self.manager();cancel=threading.Event();provision=matter.Provisioner(manager.root,cancel=cancel)
        stopped=[False]
        child=mock.Mock()
        def poll():
            if stopped[0]: return 0
            cancel.set();return None
        child.poll.side_effect=poll
        child.terminate.side_effect=lambda:stopped.__setitem__(0,True)
        with mock.patch.object(provision,'ready',return_value=False),mock.patch.object(provision,'node_ready',return_value=True),mock.patch.object(matter.subprocess,'Popen',return_value=child):
            with self.assertRaisesRegex(RuntimeError,'cancelled'):provision.install()
        child.terminate.assert_called_once();self.assertTrue(stopped[0])
        self.assertFalse((provision.runtime/'complete').exists())

    def test_corrupt_configuration_cannot_stop_normal_player(self):
        manager = self.manager()
        matter.replace(manager.private/'config.json',b'{broken')
        again = matter.Manager(manager.runtime,manager.root)
        self.assertFalse(again.config['enabled'])
        again.activate();self.assertIsNone(again.worker)

    def test_cleanup_rejects_paths_outside_application(self):
        manager=self.manager()
        with self.assertRaises(RuntimeError):manager.recycle(manager.root.parent/'other-data')
        provision=matter.Provisioner(manager.root)
        with self.assertRaises(RuntimeError):provision.move_tree(manager.root/'runtime',manager.root.parent/'outside')

    def test_local_api_and_bundle_assets_are_explicit(self):
        source = app._PAF_BUNDLED_SOURCES['PAFPlayer_web_workflows']
        self.assertIn("if not local: raise PermissionError('Matter configuration and pairing are local only')",source)
        self.assertIn("['matterSection','🏠 Matter']",Path(app.__file__).read_text(encoding='utf-8-sig'))
        self.assertEqual((ROOT/'src/PAFPlayer_matter.py').read_text(encoding='utf-8-sig'),app._PAF_BUNDLED_SOURCES['PAFPlayer_matter'])
        for name,text in matter.ASSETS.items(): self.assertEqual((ROOT/'integrations/matter'/name).read_text(encoding='utf-8-sig'),text)

    def test_shuffle_setting_is_applied_during_playback_and_pause(self):
        from test_v786_console_prompts import ConsolePromptTests
        original = app.play_audio_file
        for paused in (False,True):
            mode = [0]; shuffled = [False]
            def play(*args,**kwargs):
                kwargs.update(shuffle_mode_state=mode,shuffle_state=shuffled)
                return original(*args,**kwargs)
            with mock.patch.object(app,'play_audio_file',side_effect=play):
                ConsolePromptTests().run_preview(['web-set:shuffle_mode:1',app.STOP],paused=paused)
            self.assertEqual([1],mode);self.assertEqual([True],shuffled)

    def test_http_pairing_requires_local_client_and_workflow_token(self):
        import PAFPlayer_web_workflows as web
        manager = self.manager(); rt = manager.runtime
        rt.matter = manager;rt.token = 'local-secret';rt.settings = {'remote_uploads':True};rt.log=mock.Mock()
        owner=SimpleNamespace(workflows=rt,host='127.0.0.1',port=16667)
        for local,token,expected in [(False,'local-secret',403),(True,'wrong',403),(True,'local-secret',200)]:
            body=json.dumps({'op':'pairing'}).encode()
            handler=SimpleNamespace(command='POST',headers={'Host':'localhost:16667','Content-Length':str(len(body)),
                'X-PAF-Workflow-Token':token},_client_is_local=lambda:local,
                connection=mock.Mock(),rfile=io.BytesIO(body),_json=mock.Mock())
            self.assertTrue(web.handle(handler,owner,'/api/workflows/matter'))
            self.assertEqual(expected,handler._json.call_args.args[0])


@unittest.skipUnless(os.environ.get('PAF_MATTER_INTEGRATION_TEST')=='1','Real Node/Matter integration test is opt-in')
class MatterNodeTests(unittest.TestCase):
    def test_provisioner_installs_from_lock_with_private_node_and_reuses_runtime(self):
        root=RUN/'clean npm installation path with spaces ♫'
        manager=matter.Manager(runtime(root),root);manager.assets()
        provision=matter.Provisioner(root)
        cached_zip=root/'runtime/node'/f'node-v{matter.NODE_VERSION}-win-x64.zip'
        cached_zip.parent.mkdir(parents=True)
        shutil.copy2(ROOT/'runtime/node'/cached_zip.name,cached_zip)
        self.assertFalse(provision.node.exists())
        try:
            provision.install()
            self.assertTrue(provision.ready())
            with mock.patch.object(provision,'node_ready',return_value=True),mock.patch.object(matter.subprocess,'Popen') as child:
                provision.install();child.assert_not_called()
        finally:
            if (root/'runtime').exists():manager.recycle(root/'runtime')

    def test_authenticated_instance_handoff_reports_matter_status(self):
        from PAFPlayer_instance import Instance
        root=RUN/'instance IPC fixture';rt=runtime(root)
        rt.root=root/'integrations/matter/data/private/instance-ipc'
        rt.matter=matter.Manager(rt,root)
        instance=Instance(rt);rt.instance=instance
        self.assertTrue(instance.acquire())
        try:
            instance.start()
            result=instance.forward({'matter':{'op':'status'}})
            self.assertTrue(result['ok']);self.assertFalse(result['enabled']);self.assertTrue(result['eligible'])
            self.assertNotIn('manual',result)
        finally:instance.close()

    def test_uninstall_and_reset_recycle_isolated_data_and_keep_shared_node(self):
        root=RUN/'uninstall and reset fixtures'
        manager=matter.Manager(runtime(root),root);manager.assets();manager.settings()
        node=root/'runtime/node/keep.txt';node.parent.mkdir(parents=True);node.write_text('shared Node fixture')
        payload=root/'runtime/matter/test-payload.txt';payload.parent.mkdir();payload.write_text('disposable test fixture')
        storage=manager.private/'storage';storage.mkdir();(storage/'test.json').write_text('{}')
        manager.configure({'op':'uninstall','confirm':'UNINSTALL MATTER'});manager.worker.join(15)
        self.assertFalse(manager.worker.is_alive());self.assertFalse(payload.parent.exists())
        self.assertTrue(node.exists());self.assertTrue((manager.private/'identity.json').exists())
        manager.configure({'op':'reset-pairing','confirm':'RESET PAIRING'});manager.worker.join(15)
        self.assertFalse(manager.worker.is_alive());self.assertFalse(storage.exists())
        self.assertFalse((manager.private/'identity.json').exists());self.assertTrue(node.exists())

    def test_actual_server_start_commands_no_feedback_and_restart(self):
        private = RUN/'actual Node path with spaces ♫'/'integrations/matter/data/private'
        private.mkdir(parents=True)
        settings = {'type':'init','identity':'pafplayer-test-identity','passcode':34567890,'discriminator':2111,
                    'port':5569,'commands':json.loads((ROOT/'integrations/matter/commands.json').read_text()),'offline':False}
        manual = None
        for iteration in range(2):
            env = dict(os.environ,PAF_MATTER_RUNTIME=str(ROOT/'runtime/matter/0.18.1'),PAF_MATTER_PRIVATE=str(private),PAF_MATTER_TEST='1')
            process = subprocess.Popen([str(ROOT/'runtime/node/node-v22.23.5-win-x64/node.exe'),str(ROOT/'integrations/matter/bridge.js')],
                cwd=private,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            events=queue.Queue()
            threading.Thread(target=lambda:[events.put(json.loads(line)) for line in process.stdout if line.startswith('{')],daemon=True).start()
            def send(message): process.stdin.write(json.dumps(message)+'\n');process.stdin.flush()
            def get(kind):
                event=events.get(timeout=30)
                self.assertEqual(kind,event.get('event'),str({k:v for k,v in event.items() if k not in ('manual','qr')}))
                return event
            try:
                get('loaded');send(settings);ready=get('ready')
                self.assertEqual(12,ready['endpoints'])
                self.assertTrue(ready['manual']); self.assertTrue(ready['qr'].startswith('MT:'))
                if manual is None: manual=ready['manual']
                else:self.assertEqual(manual,ready['manual'])
                send({'type':'state','values':{'playing':True,'volume':40,'shuffle':True,'muted':False,'favorite':False,'rating':0}})
                for _ in range(2):
                    send({'type':'probe','id':'next'})
                    command=get('command');self.assertEqual('next',command['command'])
                    send({'type':'result','request':command['request'],'ok':True})
                    self.assertFalse(get('probe-done')['on'])
                send({'type':'probe-level','id':'volume','value':89})
                command=get('command');self.assertEqual('volume',command['command']);self.assertEqual(35,command['value'])
                send({'type':'result','request':command['request'],'ok':True})
                self.assertEqual(89,get('probe-level-done')['level'])
                self.assertTrue(events.empty())
            finally:
                if process.poll() is None: send({'type':'stop'})
                try: process.wait(timeout=15)
                except subprocess.TimeoutExpired: process.terminate();process.wait(timeout=5)
                process.stdin.close();process.stdout.close();process.stderr.close()
            self.assertEqual(0,process.returncode)
        self.assertTrue((private/'storage').is_dir())
        self.assertFalse((private.parent/'.matter').exists())

    def test_manager_owns_child_routes_commands_and_stops_cleanly(self):
        root=RUN/'manager lifecycle with spaces ♫'
        rt=runtime(root);manager=matter.Manager(rt,root);manager.assets()
        manager.config={'enabled':True,'port':5570}
        matter.write_json(manager.private/'config.json',manager.config)
        provision=matter.Provisioner(ROOT)
        with mock.patch.object(matter,'Provisioner',return_value=provision), mock.patch.dict(os.environ,{'PAF_MATTER_TEST':'1'}):
            try:
                manager.start()
                deadline=time.monotonic()+30
                while not manager.manual and time.monotonic()<deadline: time.sleep(.1)
                self.assertTrue(manager.manual)
                self.assertTrue(manager.status()['running'])
                duplicate=matter.Manager(rt,root)
                with self.assertRaises(RuntimeError):duplicate.start()
                manager.send({'type':'probe','id':'next'})
                action=None;deadline=time.monotonic()+5
                while action is None and time.monotonic()<deadline:
                    action=rt.server.pop_action();time.sleep(.05)
                self.assertEqual(app.NEXT_FILE,action)
                child=manager.process
                # Terminate only our isolated test child; the owner should recover once.
                child.terminate();child.wait(timeout=5)
                deadline=time.monotonic()+15
                while (manager.process is None or manager.process is child or 'running' not in manager.phase.casefold()) and time.monotonic()<deadline:
                    time.sleep(.1)
                self.assertIsNot(manager.process,child)
                self.assertTrue(manager.status()['running'])
                child=manager.process
            finally: manager.close()
        self.assertEqual(0,child.returncode)
        self.assertFalse(manager.status()['running'])
        self.assertTrue(matter.read_json(manager.private/'config.json',{})['enabled'])
        with matter.FileLock(manager.private/'bridge.lock'):pass


if __name__=='__main__': unittest.main()
