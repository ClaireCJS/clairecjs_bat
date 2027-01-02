
(()=>{
 const button=document.getElementById('djPiperSetup');
 async function sync(){
  try{
   const r=await fetch('/api/workflows/dj',{cache:'no-store'}),d=await r.json();if(!r.ok)throw Error(d.error||'Unavailable');
   const automaticReady=!!d.piper_auto_executable&&Array.isArray(d.piper_auto_voices)&&d.piper_auto_voices.length>0;
   const configuredReady=!!d.piper_available&&Number(d.piper_voices_found||0)>0&&!(Array.isArray(d.piper_missing_paths)&&d.piper_missing_paths.length);
   const ready=automaticReady||configuredReady;
   button.hidden=ready;button.setAttribute('aria-hidden',String(ready));
  }catch(_){button.hidden=false;button.removeAttribute('aria-hidden')}
 }
 sync();setInterval(()=>{if(!document.hidden)sync()},4000);
})();
