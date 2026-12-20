"""Collect only explicit browser fixture markers; never infer pass from a boot."""
from pathlib import Path
import json,hashlib,sys
W=Path(__file__).resolve().parent
runtime=sys.argv[sys.argv.index('--runtime')+1] if '--runtime' in sys.argv else 'runtime'
output=sys.argv[sys.argv.index('--output')+1] if '--output' in sys.argv else 'browser-result.json'
V=W/runtime
expected=['JavaScript and international text','WebAssembly and surviving worker','Canvas pixels','Local storage','IndexedDB write and reopen','WebRTC offer and close','Offline WebAudio rendering','webgl pixel rendering','webgl2 pixel rendering','MediaSource codec availability','H264/AAC playback, seek and replay']
results={};complete=None;logs={};decoder=json.JSONDecoder()
for name in ['serial.log','aux-serial.log']:
 p=V/name
 if not p.exists():continue
 raw=p.read_bytes();logs[name]=hashlib.sha256(raw).hexdigest()
 for line in raw.decode(errors='replace').splitlines():
  if 'ARMPARITY COMPLETE ' in line:
   try:complete=decoder.raw_decode(line.split('ARMPARITY COMPLETE ',1)[1])[0]
   except ValueError:pass
  elif 'ARMPARITY {' in line:
   try:r=decoder.raw_decode('{'+line.split('ARMPARITY {',1)[1])[0];results[r['name']]=r
   except (ValueError,KeyError):pass
status='INCOMPLETE' if '--finalize' in sys.argv else 'RUNNING'
if complete is not None:
 names=[r.get('name') for r in complete]
 if names==expected and all(r.get('status')=='PASS' for r in complete):status='PASS'
 else:status='FAIL'
 result=complete
else:result=list(results.values())
record={'status':status,'environment':'Native AROS AArch64 on QEMU raspi4b with private loader kernel and integrated Chromium engine','results':result,'expected':expected,'log_sha256':logs,'limitations':['No physical ARM hardware qualification','Offline audio is not device output','WebRTC offer/close is not a network call','No proprietary module or protected-media qualification']}
(W/output).write_text(json.dumps(record,indent=2)+'\n')
print(status)
for r in result:print(r['name'],r['status'],r.get('error',''))
