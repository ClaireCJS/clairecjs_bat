
(()=>{
 const button=document.getElementById('djTalkNow'),wake=document.getElementById('djWakeNow'),sleep=document.getElementById('djSleepNow'),status=document.getElementById('dj_status');let local=false,token=sessionStorage.getItem('paf-workflow-token')||'';
 async function refresh(){try{const r=await fetch('/api/workflows/dj',{cache:'no-store'}),d=await r.json();if(!r.ok)throw Error(d.error||'Unavailable');local=!!d.local;token=d.token||token;if(token)sessionStorage.setItem('paf-workflow-token',token);for(const control of [button,wake,sleep])control.disabled=!local}catch(_){for(const control of [button,wake,sleep])control.disabled=true}}
 async function command(control,name,message){control.disabled=true;try{await action('hash-command:'+name);if(status)status.textContent=message;setTimeout(refresh,150)}catch(e){if(status)status.textContent=String(e)}finally{await refresh()}}
 button.onclick=async()=>{button.disabled=true;try{const r=await fetch('/api/workflows/dj',{method:'POST',headers:{'Content-Type':'application/json','X-PAF-Workflow-Token':token},body:JSON.stringify({talk_now:true})}),d=await r.json();if(!r.ok||!d.accepted)throw Error(d.error||'Talk Now could not be queued');if(status)status.textContent='AI DJ: preparing or ready';button.textContent='Talk Now! queued';setTimeout(()=>button.textContent='Talk Now!',1800)}catch(e){if(status)status.textContent=String(e)}finally{await refresh()}};
 wake.onclick=()=>command(wake,'djwake','AI DJ is awake now');sleep.onclick=()=>command(sleep,'djsleep','AI DJ is sleeping now');
 refresh();setInterval(()=>{if(!document.hidden)refresh()},4000);
})();
