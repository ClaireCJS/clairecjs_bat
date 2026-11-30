"""Local-only controls for PAFPlayer's optional experimental Matter bridge."""

HTML = r'''
<section class="group" id="matterSection">
 <h3>🏠 Matter smart home · Experimental</h3>
 <p class="workflow-note">Control playback through virtual outlets and a Matter Speaker volume control. This is a development device, not a certified consumer Matter product. Google Home requires a developer integration for test VID <b>0xFFF1</b>, PID <b>0x8000</b>. A compatible Matter hub and IPv6 local network are required. <a href="https://developers.home.google.com/matter/integration/pair" target="_blank" rel="noopener">Google pairing requirements</a></p>
 <p class="workflow-note">Disabled by default. First enable downloads a private portable Node runtime and Matter.js. Pairing data stays on this computer. Disabling retains it.</p>
 <div class="workflow-tools"><label>Matter UDP port <input id="matterPort" type="number" min="1024" max="65535" value="5540"></label><button data-matter-op="enable">Enable / install</button><button data-matter-op="disable">Disable</button><button data-matter-op="restart">Restart</button></div>
 <progress id="matterProgress" max="100" value="0" aria-label="Matter installation progress"></progress>
 <pre id="matterStatus" class="workflow-status" role="status">Disabled</pre>
 <div class="workflow-tools"><button data-matter-op="pairing">Show pairing code locally</button><button data-matter-op="commission">Open pairing window</button></div>
 <pre id="matterPairing" class="workflow-secret" hidden></pre>
 <p class="workflow-note">After pairing, try “turn on PAF Playback,” “turn off PAF Playback,” “turn on PAF Next,” or “set PAF Volume to 35 percent.” Next / Previous / Stop / Toggle / Louder / Quieter reset automatically. PAF Shuffle and PAF Mute report player state. PAF Favorite and PAF Rating save local song preferences; they do not change audio tags. Voice behavior depends on your controller. Custom phrases can use Google Home automations to operate these endpoints.</p>
 <details><summary>Maintenance and custom commands</summary>
 <p class="workflow-note">Custom endpoint definitions belong in integrations/matter/data/private/commands.json. Use the shipped commands.json as a template, keep endpoint IDs stable, and restart after editing. External programs require an explicit local allowlist and opt-in. See the player manual for examples.</p>
 <div class="workflow-tools"><button data-matter-op="uninstall">Uninstall Matter runtime</button><button data-matter-op="reset-pairing">Reset pairing</button></div>
 <p class="workflow-note">Uninstall recycles the Matter runtime and retains the shared Node runtime and pairing. Reset pairing recycles fabric storage and device identity; remove the old bridge from your controller and pair again.</p>
 </details>
</section>
'''

SCRIPT = r'''
<script>(()=>{
 const section=document.getElementById('matterSection'),status=document.getElementById('matterStatus'),pairing=document.getElementById('matterPairing');let token='',local=false,busy=false;
 async function api(payload){const r=await fetch('/api/workflows/matter',payload===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json','X-PAF-Workflow-Token':token},body:JSON.stringify(payload)});const d=await r.json();if(!r.ok)throw Error(d.error||r.statusText);return d}
 function render(d){if(d.token)token=d.token;if(d.local!==undefined)local=d.local;status.textContent=(d.running?'Running · ':'')+d.phase+'\n'+(d.progress||[]).slice(-8).join('\n');document.getElementById('matterProgress').value=d.percent||0;if(document.activeElement!==document.getElementById('matterPort'))document.getElementById('matterPort').value=d.port;for(const b of section.querySelectorAll('button'))b.disabled=busy||!local;if(d.manual){pairing.hidden=false;pairing.textContent='Keep private. Pairing code: '+d.manual+'\nQR payload: '+d.qr}}
 async function poll(){if(busy||document.hidden)return;try{render(await api())}catch(e){status.textContent=String(e);for(const b of section.querySelectorAll('button'))b.disabled=true}}
 for(const button of section.querySelectorAll('[data-matter-op]'))button.onclick=async()=>{if(busy)return;const op=button.dataset.matterOp;const payload={op};if(op==='enable'){const port=Number(document.getElementById('matterPort').value);if(!Number.isInteger(port)||port<1024||port>65535){status.textContent='Enter a port from 1024 to 65535';return}payload.port=port}if(op==='reset-pairing'||op==='uninstall'){const required=op==='reset-pairing'?'RESET PAIRING':'UNINSTALL MATTER';payload.confirm=prompt('Type '+required+' to confirm.');if(payload.confirm!==required)return}busy=true;try{render(await api(payload));if(['disable','reset-pairing','uninstall'].includes(op)){pairing.hidden=true;pairing.textContent=''}}catch(e){status.textContent=String(e)}finally{busy=false;for(const b of section.querySelectorAll('button'))b.disabled=!local}};
 poll();setInterval(poll,2000);
})();</script>
'''


def augment(page):
    marker = '<div class="group section-global-config" id="globalConfigSection">'
    return page.replace(marker,HTML+marker,1).replace('</body>',SCRIPT+'</body>',1)
