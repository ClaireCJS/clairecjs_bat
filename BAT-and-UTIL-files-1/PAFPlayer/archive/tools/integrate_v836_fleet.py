from pathlib import Path
import runpy,re,ast
root=Path('PAFPlayer');p=root/'PAFPlayer.py';s=p.read_text(encoding='utf-8-sig');write=runpy.run_path(str(root/'tools/prepare_waveshare_fleet.py'))['write']
def sub(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
assert "PROGRAM_VERSION = 'V835'" in s
# Refresh bundled modules without changing unrelated bundled features.
for name in ('waveshare_fleet','waveshare_panel','title_throb','stackchan_launch','browser_timeline','youtube_frames'):
 key='PAFPlayer_'+name;assignment='_PAF_BUNDLED_SOURCES['+repr(key)+'] = '+repr((root/'src'/f'{key}.py').read_text(encoding='utf-8-sig'))
 pattern=r'^_PAF_BUNDLED_SOURCES\[(?:\x27'+key+r'\x27|"'+key+r'")\] = .*?$'
 if re.search(pattern,s,re.M):s=re.sub(pattern,lambda m:assignment,s,count=1,flags=re.M)
 else:s=s.replace('class _PAFBundledFeatures(',assignment+'\n\nclass _PAFBundledFeatures(',1)
sub("PROGRAM_VERSION = 'V835'","PROGRAM_VERSION = 'V836'")
sub("PROGRAM_RELEASE_LABEL = 'V835'","PROGRAM_RELEASE_LABEL = 'V836'\nfrom PAFPlayer_title_throb import catalog as title_throb_catalog, wave as title_throb_wave, settings_from_persisted as title_throb_load, persisted_snapshot as title_throb_snapshot\nTITLE_THROB_SETTINGS = title_throb_load({})")
sub('    pulse_phase: float = 0.0,\n) -> tuple[int, int, int]:','    pulse_phase: float = 0.0,\n    throb_target: str | None = None,\n) -> tuple[int, int, int]:')
sub('    red, green, blue = colorsys.hsv_to_rgb(hue, 0.92, pulse)','''    if throb_target and TITLE_THROB_SETTINGS[throb_target+'_throb_type']:
        mode = TITLE_THROB_SETTINGS[throb_target+'_throb_type']
        depth = TITLE_THROB_SETTINGS[throb_target+'_throb_depth']/100
        pulse = 1.0 if mode == 1 else 1-depth+depth*title_throb_wave(mode,
            position/max(.001,throb_seconds)+pulse_phase, TITLE_THROB_SETTINGS[throb_target+'_throb_shape'])
    red, green, blue = colorsys.hsv_to_rgb(hue, 0.92, pulse)''')
sub('return metadata_rainbow_rgb(position, 0.0, throb_seconds=throb_seconds)','return metadata_rainbow_rgb(position, 0.0, throb_seconds=throb_seconds, throb_target="song")')
sub('position, 0.5, throb_seconds=throb_seconds, pulse_phase=0.5','position, 0.5, throb_seconds=throb_seconds, pulse_phase=0.5, throb_target="artist"')
sub('PLAYER_SETTING_DEFAULTS: dict[str, int] = {','PLAYER_SETTING_DEFAULTS: dict[str, int] = {\n    **title_throb_snapshot(title_throb_load({})),')
sub('    throb_settings = load_player_settings()','    throb_settings = load_player_settings()\n    TITLE_THROB_SETTINGS.update(title_throb_load(throb_settings))')
sub('    def apply_mode_settings(settings: dict[str, int]) -> None:\n','    def apply_mode_settings(settings: dict[str, int]) -> None:\n        TITLE_THROB_SETTINGS.update(title_throb_load(settings))\n')
sub('            "ArtistThrobMs":round(artist_throb_seconds*1000),','            **title_throb_snapshot(TITLE_THROB_SETTINGS),\n            "ArtistThrobMs":round(artist_throb_seconds*1000),')
sub('                "ArtistThrobMs":throb_periods_state[0],','                **title_throb_snapshot(TITLE_THROB_SETTINGS),\n                "ArtistThrobMs":throb_periods_state[0],')
sub('                        artist_throb_ms=round(artist_throb_seconds*1000),','                        **TITLE_THROB_SETTINGS,\n                        artist_throb_ms=round(artist_throb_seconds*1000),')
sub('        elif key in {"artist_throb_ms","song_throb_ms"}:','''        elif key in TITLE_THROB_SETTINGS:
            value=max(0,min(39 if key.endswith('_type') else 100,value))
            TITLE_THROB_SETTINGS[key]=value
            saved_key=''.join(part.title() for part in key.split('_'))
            save_player_setting_value(saved_key,value)
            if web_server is not None: web_server.publish(**{key:value})
        elif key in {"artist_throb_ms","song_throb_ms"}:''')
sub('        "artist_throb_ms": (100,60000),','        **{target+"_throb_"+field:(0,39 if field=="type" else 100) for target in ("artist","song") for field in ("type","depth","shape")},\n        "artist_throb_ms": (100,60000),')
sub('    schema["title_styles"] =', '''    schema["throb_algorithms"] = title_throb_catalog()
    for target, label in (("artist","Artist"),("song","Song title")):
        schema["selects"].append({"key":target+"_throb_type","label":label+" throb type","options":title_throb_catalog(),"theme":"karaoke"})
        for field, caption in (("depth","Throb depth"),("shape","Shape")):
            schema["sliders"].append({"key":target+"_throb_"+field,"label":caption,"min":0,"max":100,"step":1,"suffix":"%","theme":"karaoke","numeric":True})
    schema["title_styles"] =''')
sub(' ["artist_throb_ms","ArtistThrobMs"],["song_throb_ms","SongThrobMs"],',' ["artist_throb_ms","ArtistThrobMs"],["song_throb_ms","SongThrobMs"],\n '+','.join('["'+t+'_throb_'+f+'","'+t.title()+'Throb'+f.title()+'"]' for t in ('artist','song') for f in ('type','depth','shape'))+',')
# Runtime config snapshots also preserve the six new keys.
a=s.index('def _global_config_runtime_settings(');b=s.index('\ndef ',a+4);segment=s[a:b]
assert '    return settings' in segment
s=s[:a]+segment.replace('    return settings','    settings.update(title_throb_snapshot({key:runtime_state.get(key,value) for key,value in TITLE_THROB_SETTINGS.items()}))\n    return settings')+s[b:]
sub('<div class="group" id="waveshareFrameSection">\n  <h3>Waveshare Frame Integration</h3>\n  <p><a href="/screens" target="_blank" rel="noopener">Manage screens: reboot or force firmware update</a></p>', '''<details class="group" id="waveshareFrameSection">
  <summary style="cursor:pointer;font-weight:bold">Waveshare Frame Integration <a href="/screens" target="_blank" rel="noopener" aria-label="Open screen management in a separate page" title="Open in a separate page" style="float:right" onclick="event.stopPropagation()">↗</a></summary>
  <iframe id="waveshareFleetFrame" title="Waveshare screens" data-src="/screens?embedded=1" style="width:100%;height:240px;border:0" loading="lazy"></iframe>''')
sub('  <div id="framePreviewResult" aria-live="polite" style="font-size:1.6em;white-space:pre-wrap"></div>\n</div>','  <div id="framePreviewResult" aria-live="polite" style="font-size:1.6em;white-space:pre-wrap"></div>\n</details>')
sub('<div class="control-grid" id="karaokeControls"></div>','<div class="control-grid" id="karaokeControls"></div><h4>Artist animation</h4><div class="control-grid" id="artistThrobControls"></div><h4>Song title animation</h4><div class="control-grid" id="songThrobControls"></div>')
sub("else if(['artist_throb_ms','song_throb_ms'].includes(item.key)) host=karaoke;","else if(item.key.startsWith('artist_throb_')) host=document.getElementById('artistThrobControls');\n    else if(item.key.startsWith('song_throb_')) host=document.getElementById('songThrobControls');")
sub('function syncControls(s){','function syncControls(s){\n  syncThrobControls(s);')
sub('async function build(){','''function syncThrobControls(state={}){
  if(!controlSchema)return;
  for(const target of ['artist','song']){
    const picker=document.getElementById('ctl-'+target+'_throb_type');
    const mode=Number(state[target+'_throb_type']??(picker?picker.value:0));
    const algorithm=(controlSchema.throb_algorithms||[]).find(a=>Number(a.value)===mode);
    if(!algorithm)continue;
    for(const [field,control] of [['ms','speed'],['depth','depth'],['shape','shape']]){
      const box=document.querySelector('[data-control-key="'+target+'_throb_'+field+'"]');
      if(box)box.hidden=!algorithm.controls.includes(control);
    }
    if(picker&&!picker.dataset.throbBound){picker.dataset.throbBound='1';picker.addEventListener('change',()=>syncThrobControls());}
    const shape=document.querySelector('[data-control-key="'+target+'_throb_shape+'"]');
  }
}
function setupFleetEmbed(){
  const section=document.getElementById('waveshareFrameSection'),frame=document.getElementById('waveshareFleetFrame');
  if(!section||!frame)return;
  section.addEventListener('toggle',()=>{if(section.open&&!frame.getAttribute('src'))frame.src=frame.dataset.src});
  window.addEventListener('message',event=>{if(event.source===frame.contentWindow&&event.data?.kind==='waveshare-height')frame.style.height=Math.max(200,Math.min(12000,Number(event.data.height)||240))+'px'});
}
async function build(){
  setupFleetEmbed();'''.replace('    const shape=document.querySelector(\'[data-control-key="\'+target+\'_throb_shape+\'"]\');\n',''))
# iframe parameter stays on the local management service redirect.
sub('                        location = ensure_server(Path(__file__).resolve().parent)','                        location = ensure_server(Path(__file__).resolve().parent)\n                        if "embedded=1" in self.path: location += "?embedded=1"')
sub('                    elif command == "restore" or command.startswith("restore "):','''                    elif command in ('robot','stackchan','chan','sc'):
                        try:
                            from PAFPlayer_stackchan_launch import launch_face
                            result=launch_face()
                            set_transient_notice(result['message'], seconds=8.0)
                        except (OSError,ValueError) as exc:
                            set_transient_notice('StackChan: '+str(exc), seconds=10.0)
                    elif command == "restore" or command.startswith("restore "):''')
ast.parse(s)
write(p,s)
print('V836 integrations written with verified backup')
