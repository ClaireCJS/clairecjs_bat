from pathlib import Path
import runpy,ast
p=Path('PAFPlayer/PAFPlayer.py');s=p.read_text(encoding='utf-8-sig');write=runpy.run_path('PAFPlayer/tools/prepare_waveshare_fleet.py')['write']
def sub(a,b):
 global s
 assert s.count(a)==1,(a[:70],s.count(a));s=s.replace(a,b)
sub('TITLE_THROB_SETTINGS = title_throb_load({})','TITLE_THROB_SETTINGS = title_throb_load({})\nWAVESHARE_TIMING = {"waveshare_lyric_advance_ms":0}')
sub('    **title_throb_snapshot(title_throb_load({})),','    **title_throb_snapshot(title_throb_load({})),\n    "WaveshareLyricAdvanceMs":0,')
sub('    TITLE_THROB_SETTINGS.update(title_throb_load(throb_settings))','    TITLE_THROB_SETTINGS.update(title_throb_load(throb_settings))\n    WAVESHARE_TIMING["waveshare_lyric_advance_ms"]=max(0,min(500,int(throb_settings.get("WaveshareLyricAdvanceMs",0))))')
sub('        TITLE_THROB_SETTINGS.update(title_throb_load(settings))','        TITLE_THROB_SETTINGS.update(title_throb_load(settings))\n        WAVESHARE_TIMING["waveshare_lyric_advance_ms"]=max(0,min(500,int(settings.get("WaveshareLyricAdvanceMs",0))))')
sub('        elif key in TITLE_THROB_SETTINGS:','''        elif key == "waveshare_lyric_advance_ms":
            value=max(0,min(500,value))
            WAVESHARE_TIMING[key]=value
            save_player_setting_value("WaveshareLyricAdvanceMs",value)
            if web_server is not None: web_server.publish(**WAVESHARE_TIMING)
        elif key in TITLE_THROB_SETTINGS:''')
sub('                        **TITLE_THROB_SETTINGS,','                        **TITLE_THROB_SETTINGS,\n                        **WAVESHARE_TIMING,')
sub('\n            **title_throb_snapshot(TITLE_THROB_SETTINGS),','\n            **title_throb_snapshot(TITLE_THROB_SETTINGS),\n            "WaveshareLyricAdvanceMs":WAVESHARE_TIMING["waveshare_lyric_advance_ms"],')
sub('\n                **title_throb_snapshot(TITLE_THROB_SETTINGS),','\n                **title_throb_snapshot(TITLE_THROB_SETTINGS),\n                "WaveshareLyricAdvanceMs":WAVESHARE_TIMING["waveshare_lyric_advance_ms"],')
sub('        "artist_throb_ms": (100,60000),','        "waveshare_lyric_advance_ms":(0,500),\n        "artist_throb_ms": (100,60000),')
sub('    schema["throb_algorithms"] = title_throb_catalog()','''    schema["sliders"].append({"key":"waveshare_lyric_advance_ms","label":"Lyric display advance","min":0,"max":500,"step":1,"suffix":" ms early","theme":"karaoke","numeric":True,"tooltip":"Schedule lyrics early to compensate display latency. Does not subtract latency from measurements."})
    schema["throb_algorithms"] = title_throb_catalog()''')
sub('    <iframe id="waveshareFleetFrame"','    <iframe id="waveshareFleetFrame"') if False else None
sub('  <label class="toggle"><input type="checkbox" id="frameReverseEmoji">','  <div class="control-grid" id="waveshareTimingControls"></div><p id="waveshareLastTiming" aria-live="polite">Last timing test: not recorded yet.</p>\n  <label class="toggle"><input type="checkbox" id="frameReverseEmoji">')
a=s.index('<details class="group" id="waveshareFrameSection">');b=s.index('</details>',a)+len('</details>');block=s[a:b];s=s[:a]+s[b:];marker='<div class="group section-playlist" id="playlistSection">';assert s.count(marker)==1;s=s.replace(marker,block+'\n'+marker)
sub("else if(item.key.startsWith('artist_throb_'))", "else if(item.key==='waveshare_lyric_advance_ms') host=document.getElementById('waveshareTimingControls');\n    else if(item.key.startsWith('artist_throb_'))")
sub('  setupFleetEmbed();','''  setupFleetEmbed();
  fetch('/api/waveshare-timing').then(r=>r.ok?r.json():null).then(data=>{
    const el=document.getElementById('waveshareLastTiming'),m=data?.last_test;
    if(el&&m)el.textContent='Last tested: '+m.firmware+' · '+m.tested_at+' · advance '+m.advance_ms+' ms · measured pipeline p95 '+m.intrinsic_p95_ms+' ms · net refresh offset p95 '+m.raw_p95_ms+' ms. '+m.measurement;
  }).catch(()=>{});''')
sub('                if path == "/api/waveshare-options":','''                if path == "/api/waveshare-timing":
                    from PAFPlayer_waveshare_timing import load_last_test
                    self._json(200,{"last_test":load_last_test(Path(__file__).resolve().parent)})
                    return
                if path == "/api/waveshare-options":''') if s.count('                if path == "/api/waveshare-options":')==1 else None
# The same options path occurs in GET and POST; only GET needs the measurement route.
if 'if path == "/api/waveshare-timing":' not in s:
 needle='                if path == "/api/waveshare-options":';s=s.replace(needle,'                if path == "/api/waveshare-timing":\n                    from PAFPlayer_waveshare_timing import load_last_test\n                    self._json(200,{"last_test":load_last_test(Path(__file__).resolve().parent)})\n                    return\n'+needle,1)
sub('                        self._json(200, subtitles)','                        self._json(200, {**subtitles, **WAVESHARE_TIMING})')
# Save timing across global configuration profiles as well.
sub(' ["artist_throb_ms","ArtistThrobMs"],',' ["waveshare_lyric_advance_ms","WaveshareLyricAdvanceMs"],["artist_throb_ms","ArtistThrobMs"],')
sub('    settings.update(title_throb_snapshot({key:runtime_state.get(key,value) for key,value in TITLE_THROB_SETTINGS.items()}))','    settings.update(title_throb_snapshot({key:runtime_state.get(key,value) for key,value in TITLE_THROB_SETTINGS.items()}))\n    settings["WaveshareLyricAdvanceMs"]=max(0,min(500,int(runtime_state.get("waveshare_lyric_advance_ms",WAVESHARE_TIMING["waveshare_lyric_advance_ms"]))))')
module=Path('PAFPlayer/src/PAFPlayer_waveshare_timing.py').read_text(encoding='utf-8-sig');s=s.replace('class _PAFBundledFeatures(',"_PAF_BUNDLED_SOURCES['PAFPlayer_waveshare_timing'] = "+repr(module)+'\n\nclass _PAFBundledFeatures(',1)
ast.parse(s);write(p,s)
