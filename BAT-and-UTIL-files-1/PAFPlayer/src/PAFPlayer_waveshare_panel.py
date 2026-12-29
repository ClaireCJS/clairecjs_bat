"""Waveshare fleet browser UI and its fixed RGB565 screenshot format."""
import binascii
import struct
import zlib


def framebuffer_png(data, width=1024, height=600):
    if len(data) != width * height * 2:
        raise ValueError('The screen returned an incomplete screenshot')
    rows = bytearray()
    offset = 0
    for _ in range(height):
        rows.append(0)
        for _ in range(width):
            pixel = data[offset] | data[offset + 1] << 8
            offset += 2
            r, g, b = pixel >> 11, (pixel >> 5) & 63, pixel & 31
            rows.extend(((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)))
    def chunk(kind, value):
        return struct.pack('>I', len(value)) + kind + value + struct.pack('>I', binascii.crc32(kind + value))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows, 3)) + chunk(b'IEND', b''))


PAGE = r'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PAFPlayer · Waveshare displays</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{background:#17131c;color:#f5edf8;font:16px system-ui;margin:24px auto;padding:16px;max-width:1100px}
body.embedded{margin:0;max-width:none;padding:8px;background:#17131c}h1{font-size:1.4rem;margin:0 0 8px}p{line-height:1.45}.muted{color:#c7b8cf}.toolbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:14px 0}
button,input{font:inherit;padding:10px 13px;border-radius:8px;border:1px solid #665471}button{background:#c63bad;color:white;cursor:pointer}button.secondary{background:#302536}button:disabled{opacity:.45;cursor:default}input{background:#211b28;color:inherit;min-width:190px}button:focus-visible,input:focus-visible{outline:3px solid #ed9be0;outline-offset:2px}
#status{min-height:1.5em}#status.success{color:#8ce4b7}#status.error{color:#ffb2b2}#screens{display:grid;grid-template-columns:repeat(auto-fit,minmax(285px,1fr));gap:14px}
article{background:#211b28;border:1px solid #63506d;border-radius:12px;padding:16px;min-width:0}article h2{font-size:1.1rem;margin:0 0 10px}.badge{font-size:.8rem;border-radius:20px;background:#403148;padding:4px 9px;margin-left:8px;white-space:nowrap}.leader{background:#624116;color:#ffe1a4}.online{color:#8ce4b7}.offline{color:#ffb2b2}dl{display:grid;grid-template-columns:auto 1fr;gap:6px 10px;font-size:.9rem}dt{color:#bfb0c8}dd{margin:0;overflow-wrap:anywhere}.actions{display:flex;gap:7px;flex-wrap:wrap;margin:12px 0}.actions button{font-size:.9rem;padding:8px 10px}.shot{display:block;width:100%;aspect-ratio:1024/600;object-fit:contain;border-radius:6px;background:#110d15}.shot:empty{display:none}.shot-note{font-size:.8rem;color:#c7b8cf}.empty{padding:20px;border:1px dashed #796484;border-radius:10px}.release{padding:12px;background:#2c2233;border-radius:8px}.release strong{color:#ed9be0}details{font-size:.85rem;color:#c7b8cf}
</style></head><body><h1>Waveshare displays</h1><p class="muted">The most recently touched display leads the swarm and shares current and next-song payloads.</p>
<div class="toolbar"><button id="find">Find screens</button><label><span class="muted">Or enter an IP </span><input id="address" placeholder="192.168.87.100" aria-label="Screen IP address"></label><button class="secondary" id="add">Connect</button><button class="secondary" id="captureAll">Capture all screenshots</button></div>
<div id="release" class="release"></div><p id="status" role="status" aria-live="polite">Looking for displays…</p><div id="screens"></div>
<script>
if(new URLSearchParams(location.search).get('embedded')==='1')document.body.classList.add('embedded');
let token='',latest=null;const cards=new Map(),shots=new Map(),busy=new Set();const status=document.querySelector('#status');
function message(text,error=false){status.textContent=text;status.className=error?'error':'success'}
async function request(path,body,blob=false){const r=await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-PAF-Fleet-Token':token},body:body?JSON.stringify(body):undefined,cache:'no-store'});if(!r.ok){let v={};try{v=await r.json()}catch{}throw Error(v.error||'Request failed ('+r.status+')')}return blob?r.blob():r.json()}
function version(v){return String(v||'0').replace(/^v/i,'').split('.').map(x=>parseInt(x,10)||0)}function compare(a,b){a=version(a);b=version(b);for(let i=0;i<Math.max(a.length,b.length);i++){const d=(a[i]||0)-(b[i]||0);if(d)return d}return 0}
function field(dl,name,value){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=name;dd.textContent=value;dl.append(dt,dd)}
function button(text,handler,disabled=false){const b=document.createElement('button');b.textContent=text;b.disabled=disabled;b.onclick=handler;return b}
async function act(s,operation){const target=latest.release,from=s.version||'unknown';let text=operation==='reboot'?'Reboot display '+s.ip+'?':'Install firmware v'+target+' on '+s.ip+'?\nCurrently installed: v'+from+'.';if(operation==='update'&&compare(target,from)<0)text+='\nThis is an older firmware version (a downgrade).';if(!confirm(text+'\nSaved Wi-Fi, IP and display settings will be preserved.'))return;try{const v=await request('/api/fleet/action',{ip:s.ip,operation,target_version:target});message(v.accepted?(operation==='reboot'?'Reboot requested for '+s.ip+'.':'Updating '+s.ip+' from v'+from+' to v'+target+'.')+' The display will reconnect.':'The command was not accepted.');setTimeout(()=>refresh(false),4000)}catch(e){message(e.message,true)}}
async function capture(ip){if(busy.has(ip))return;busy.add(ip);render();try{const blob=await request('/api/fleet/screenshot',{ip},true);const old=shots.get(ip);if(old)URL.revokeObjectURL(old.url);shots.set(ip,{url:URL.createObjectURL(blob),time:new Date().toLocaleTimeString()});message('Screenshot captured from '+ip+'.')}catch(e){message(ip+': '+e.message,true)}finally{busy.delete(ip);render()}}
function render(){if(!latest)return;document.querySelector('#release').replaceChildren();const title=document.createElement('strong');title.textContent='Firmware available on this PC: v'+latest.release;document.querySelector('#release').append(title,document.createTextNode(' · Each display’s installed version and update target are listed below.'));const host=document.querySelector('#screens');host.replaceChildren();if(!latest.screens.length){const p=document.createElement('p');p.className='empty';p.textContent='No displays found yet. Use Find screens first, or connect an IP address.';host.append(p)}for(const s of latest.screens){const row=document.createElement('article'),h=document.createElement('h2'),badge=document.createElement('span'),dl=document.createElement('dl');h.textContent=s.ip;badge.className='badge'+(s.leader?' leader':'');badge.textContent=s.error?'Offline':s.leader?'Leader':'Follower';h.append(badge);field(dl,'Connection',s.error?'Not responding':'Found · connected');field(dl,'Installed firmware',s.version?'v'+s.version:'Not read yet');field(dl,'Screen ID',s.id||'Not read yet');field(dl,'Update target','v'+latest.release);if(s.upstream)field(dl,'Following',s.upstream);if(s.boot_reason)field(dl,'Last restart',s.boot_reason);row.append(h,dl);const actions=document.createElement('div');actions.className='actions';const delta=compare(latest.release,s.version);const label=!s.version?'Install v'+latest.release:delta===0?'Reinstall v'+latest.release:delta<0?'Install older v'+latest.release:'Update v'+s.version+' → v'+latest.release;actions.append(button('Screenshot',()=>capture(s.ip),!!s.error||busy.has(s.ip)),button('Reboot',()=>act(s,'reboot'),!!s.error),button(label,()=>act(s,'update'),!!s.error));row.append(actions);const shot=shots.get(s.ip);if(shot){const a=document.createElement('a'),img=document.createElement('img'),note=document.createElement('p');img.className='shot';img.alt='Screenshot from Waveshare '+s.ip;img.src=shot.url;a.href=shot.url;a.target='_blank';a.rel='noopener';a.title='Open full-size screenshot';a.append(img);note.className='shot-note';note.textContent='Captured '+shot.time+' · Click for full size';row.append(a,note)}else{const note=document.createElement('p');note.className='shot-note';note.textContent=busy.has(s.ip)?'Capturing screenshot…':'No screenshot captured yet';row.append(note)}if(s.error){const detail=document.createElement('details'),summary=document.createElement('summary'),p=document.createElement('p');summary.textContent='Connection details';p.textContent=s.error;detail.append(summary,p);row.append(detail)}host.append(row)}resizeParent()}
function resizeParent(){if(parent!==window)parent.postMessage({kind:'paf-fleet-height',height:document.documentElement.scrollHeight},'*')}
async function refresh(announce=false){try{latest=await request('/api/fleet');token=latest.token||token;render();if(announce){const found=latest.screens.filter(x=>!x.error&&x.version);message(found.length?'Found '+found.length+' display'+(found.length===1?'':'s')+' · '+found.filter(x=>x.leader).length+' leader.':'No connected displays found yet.')}}catch(e){message(e.message,true)}}
document.querySelector('#find').onclick=async()=>{message('Finding screens…');try{await request('/api/fleet/discover',{});await refresh(true)}catch(e){message(e.message,true)}};
document.querySelector('#add').onclick=async()=>{try{const ip=document.querySelector('#address').value.trim();const r=await request('/api/fleet/add',{ip});await refresh(false);message(r.found?'Found '+ip+' · '+(r.screen.leader?'Leader':'Follower')+'.':'No response from '+ip+' yet. Check its power and Wi-Fi.',!r.found)}catch(e){message(e.message,true)}};
document.querySelector('#address').onkeydown=e=>{if(e.key==='Enter')document.querySelector('#add').click()};document.querySelector('#captureAll').onclick=async()=>{const screens=(latest?.screens||[]).filter(x=>!x.error);if(!screens.length){message('Find a connected display first.',true);return}await Promise.allSettled(screens.map(s=>capture(s.ip)))};
new ResizeObserver(resizeParent).observe(document.body);refresh(true);setInterval(()=>refresh(false),5000);
</script></body></html>'''
