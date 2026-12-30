"""Desktop Background tab and machine-local settings endpoint."""
from __future__ import annotations

import json
import os
from threading import Lock

from PAFPlayer_desktop_wallpaper import DesktopWallpaper, preferences
from PAFPlayer_tray_machine import MachineSettings


ROUTE = '/api/desktop-background'
SETTINGS_LOCK = Lock()

PAGE = '''<section class="group" id="desktopBackgroundSection" hidden>
  <h3>Desktop Background</h3>
  <div class="web-config-box">
    <label class="toggle"><input type="checkbox" id="desktopBgEnabled">Use album artwork as wallpaper</label>
    <div id="desktopBgFields"></div>
    <div class="web-bg-profile-row">
      <label>Profile name <input id="desktopProfileName" maxlength="64"></label>
      <button id="desktopProfileSave" class="secondary-button" type="button">Save profile</button>
      <label>Saved profiles <select id="desktopProfiles"></select></label>
      <button id="desktopProfileLoad" class="secondary-button" type="button">Load profile</button>
      <button id="desktopProfileDelete" class="secondary-button" type="button">Delete profile</button>
    </div>
    <button id="desktopBgSave" class="secondary-button" type="button">Apply wallpaper settings</button>
    <button id="desktopBgRefresh" class="secondary-button" type="button">Refresh monitor list</button>
    <p id="desktopBgMonitors"></p>
    <p id="desktopBgStatus" role="status"></p>
  </div>
</section>'''

SCRIPT = r'''<script>
(async function(){
  const el=id=>document.getElementById(id), section=el('desktopBackgroundSection');
  if(!section)return;
  const fields=el('desktopBgFields'), status=el('desktopBgStatus'), inputs={};
  const roles={cover:'Cover',back:'Back',disc:'Disc / CD / Vinyl',inlay:'Inlay / Booklet',any:'Any art',none:'None'};
  function field(label,input){
    const row=document.createElement('div'); row.className='web-config-field';
    const caption=document.createElement('label'); caption.htmlFor=input.id; caption.textContent=label;
    row.append(caption,input); fields.append(row); return caption;
  }
  function select(name,label,choices){
    const input=document.createElement('select');input.id='desktop-'+name;
    for(const [value,title] of Object.entries(choices))input.add(new Option(title,value));
    inputs[name]=input;field(label,input);
  }
  function slider(name,label,min,max,step,display){
    const input=document.createElement('input');
    Object.assign(input,{type:'range',id:'desktop-'+name,min,max,step,className:'web-bg-wide-range'});
    inputs[name]=input;
    const caption=field(label,input);
    input.addEventListener('input',()=>{caption.textContent=label+' '+display(Number(input.value));});
  }
  for(let i=0;i<4;i++)select('art'+i,['First art','Second art','Third art','Fourth art'][i],roles);
  select('distribution','Multiple monitors',{ranked:'Different art in priority order',same:'Same main artwork'});
  select('layout','Main artwork layout',{fit:'Fit to screen',width:'Stretch to width',height:'Stretch to height',
                                          stretch:'Stretch both dimensions',actual:'Actual size'});
  select('crop','Crop placement',{alternate:'Spread across monitors showing the same art',center:'Center',
                                  start:'Top or left',end:'Bottom or right'});
  select('edge','Fill empty space',{extend:'Extend edge pixels',mirror:'Mirror edges',blur:'Blurred artwork',solid:'Black'});
  select('tiling','Fill with smaller artwork',{other:'Other artwork',main:'Main artwork',all:'All artwork',none:'Off'});
  const checker=document.createElement('input'); Object.assign(checker,{type:'checkbox',id:'desktop-checkerboard'});
  field('Checkerboard tiling',checker);
  slider('scale','Scaling ratio',-300,100,1,n=>Number((10**(n/100)).toPrecision(3))+'×');
  const scale=inputs.scale;
  scale.addEventListener('change',()=>{if(Math.abs(Number(scale.value))<=3){scale.value=0;scale.dispatchEvent(new Event('input'));}});
  for(const [key,label,max] of [['brightness','Brightness',200],['saturation','Saturation',200],['opacity','Opacity',100]]){
    slider(key,label,0,max,1,n=>n+'%');
  }
  function read(){
    const config={};
    for(const key of ['distribution','layout','crop','edge','tiling'])config[key]=inputs[key].value;
    for(const key of ['brightness','saturation','opacity'])config[key]=Number(inputs[key].value);
    config.scale=10**(Number(scale.value)/100);
    config.order=Array.from({length:4},(_,i)=>inputs['art'+i].value);
    config.checkerboard=checker.checked;
    return config;
  }
  function show(config){
    config.order.forEach((value,i)=>inputs['art'+i].value=value);
    for(const key of ['distribution','layout','crop','edge','tiling','brightness','saturation','opacity'])inputs[key].value=config[key];
    scale.value=Math.round(100*Math.log10(config.scale));checker.checked=config.checkerboard;
    for(const key of ['scale','brightness','saturation','opacity'])inputs[key].dispatchEvent(new Event('input'));
  }
  const profiles=el('desktopProfiles'), monitorText=el('desktopBgMonitors');
  async function request(body){
    const options=body?{method:'POST',headers:{'Content-Type':'application/json','X-PAF-Desktop':'1'},body:JSON.stringify(body)}:{};
    const response=await fetch('/api/desktop-background',options);
    if(response.status===403&&!body)return null;
    const data=await response.json();
    if(!response.ok)throw new Error(data.error||response.statusText);
    return data;
  }
  function update(data){
    el('desktopBgEnabled').checked=data.enabled;show(data.config);
    profiles.replaceChildren(...data.profiles.map(name=>new Option(name,name)));
    monitorText.textContent=data.monitors.length?'Monitor order · '+data.monitors.map((size,i)=>
      (i+1)+(i===0?' (primary)':'')+' '+size.join(' × ')).join(' · '):data.monitor_error||'No active monitors detected.';
    if(data.wallpaper_error)status.textContent=data.wallpaper_error;
  }
  async function apply(operation){
    status.textContent='';
    try{
      const data=await request({operation,config:read(),enabled:el('desktopBgEnabled').checked,
        name:operation==='save-profile'?el('desktopProfileName').value:profiles.value});
      if(!data)return;
      update(data);
      if(!data.wallpaper_error)status.textContent=operation==='apply'?'Wallpaper settings saved.':'Wallpaper profiles updated.';
    }catch(error){status.textContent=error.message;}
  }
  try{
    const data=await request();
    if(!data)return;
    update(data);section.hidden=false;
    if(document.getElementById('configTabs').childElementCount){
      // The config builder may already have run before the local request finished.
      const frame=el('choicesFrame');
      if(frame&&!frame.querySelector('[data-target="desktopBackgroundSection"]')){
        if(typeof frame._pafConfigScrollHandler==='function')frame.removeEventListener('scroll',frame._pafConfigScrollHandler);
        setupConfigTabs();
      }
    }
  }catch(_error){return;}
  el('desktopBgSave').onclick=()=>apply('apply');
  el('desktopProfileSave').onclick=()=>apply('save-profile');
  el('desktopProfileLoad').onclick=()=>apply('load-profile');
  el('desktopProfileDelete').onclick=()=>apply('delete-profile');
  el('desktopBgRefresh').onclick=async()=>{try{
    const data=await request();
    if(data)update(data);
  }catch(error){status.textContent=error.message;}};
})();
</script>'''


def handle(handler, owner, path):
    if path != ROUTE:
        return False
    from PAFPlayer_web_workflows import authorized

    try:
        runtime = owner.workflows
        if os.name != 'nt' or not authorized(handler, owner, runtime):
            raise PermissionError('Open Web Config on the Windows computer whose wallpaper you want to change')
        settings = MachineSettings()
        with SETTINGS_LOCK:
            profiles = settings.read_wallpaper_value('WallpaperProfiles', {})
            profiles = profiles if isinstance(profiles, dict) else {}
            config = preferences(settings.read_wallpaper_value('WallpaperLayout', {}))
            enabled = settings.options()['album_wallpaper']
            if handler.command == 'POST':
                if handler.headers.get('X-PAF-Desktop') != '1':
                    raise PermissionError('Desktop settings require the Web Config request header')
                length = int(handler.headers.get('Content-Length', '0'))
                if not 0 < length <= 8192:
                    raise ValueError('Invalid wallpaper settings size')
                body = json.loads(handler.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError('Expected wallpaper settings')
                action, name = body.get('operation'), body.get('name')
                if action == 'apply':
                    if type(body.get('enabled')) is not bool:
                        raise ValueError('Wallpaper enabled must be true or false')
                    enabled = body['enabled']
                    config = preferences(body.get('config'))
                    settings.write_wallpaper_value('WallpaperLayout', config)
                    settings.set_option('album_wallpaper', enabled)
                elif action in ('save-profile', 'load-profile', 'delete-profile'):
                    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64:
                        raise ValueError('Enter a profile name or select a saved profile')
                    name = name.strip()
                    if action == 'save-profile':
                        if name not in profiles and len(profiles) >= 32:
                            raise ValueError('Delete a profile before saving another')
                        profiles[name] = preferences(body.get('config'))
                        settings.write_wallpaper_value('WallpaperProfiles', profiles)
                        config = profiles[name]
                    elif name not in profiles:
                        raise ValueError('Select an existing wallpaper profile')
                    elif action == 'load-profile':
                        config = preferences(profiles[name])
                        settings.write_wallpaper_value('WallpaperLayout', config)
                    else:
                        del profiles[name]
                        settings.write_wallpaper_value('WallpaperProfiles', profiles)
                else:
                    raise ValueError('Unknown wallpaper settings operation')
        monitor_error = ''
        monitors = []
        try:
            with DesktopWallpaper() as desktop:
                monitors = [[w, h] for _, _x, _y, w, h in desktop.monitors()]
        except OSError as exc:
            monitor_error = str(exc)
        machine = getattr(getattr(runtime, 'tray', None), '_machine', None)
        handler._json(200, {'config': config, 'enabled': enabled, 'profiles': sorted(profiles),
                            'monitors': monitors, 'monitor_error': monitor_error,
                            'wallpaper_error': getattr(machine, 'last_error', '')})
    except PermissionError as exc:
        handler._json(403, {'error': str(exc)})
    except (ValueError, TypeError) as exc:
        handler._json(400, {'error': str(exc)})
    except OSError as exc:
        handler._json(503, {'error': str(exc)})
    return True

