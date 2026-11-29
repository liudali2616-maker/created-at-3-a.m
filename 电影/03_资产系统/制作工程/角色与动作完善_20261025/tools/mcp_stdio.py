"""Codex STDIO entry: reuse/start only this project's hidden Blender worker."""
import os,socket,subprocess,sys,time,json
from pathlib import Path
P=Path(__file__).resolve().parent.parent
os.environ['DISABLE_TELEMETRY']='true'
os.environ['BLENDER_HOST']='127.0.0.1';os.environ['BLENDER_PORT']='19876'

def listening():
 with socket.socket() as s:
  s.settimeout(.3)
  return s.connect_ex(('127.0.0.1',19876))==0

if not listening():
 stop=P/'checks/stop_bridge'
 if stop.exists():stop.unlink()
 resource=P.parent/'网络资源整合_20261025'
 selection_file=resource/'checks/blender_runtime_selection.json'
 selection=json.loads(selection_file.read_text(encoding='utf-8')) if selection_file.is_file() else {}
 binary=Path(selection.get('binary',r'E:\AI_Train\Blender\blender-4.5.14-windows-x64\blender.exe'))
 if not binary.is_file():raise SystemExit('The selected project Blender executable is missing; see project runtime selection.')
 if selection.get('runtime_directory'):
  runtime=resource/selection['runtime_directory']
  for key,folder in [('BLENDER_USER_CONFIG','config'),('BLENDER_USER_SCRIPTS','scripts'),('BLENDER_USER_EXTENSIONS','extensions')]:
   directory=runtime/folder;directory.mkdir(parents=True,exist_ok=True);os.environ[key]=str(directory)
 args=[str(binary),'--background','--factory-startup','--disable-autoexec']
 selected_native=resource/selection.get('native_directory','blender')
 actor=resource/selection['default_native'] if selection.get('default_native') else selected_native/'写实仓储室_网络资源拼装.blend'
 if not actor.exists():actor=resource/'blender/写实仓储室_网络资源拼装.blend'
 if not actor.exists():actor=resource/'blender/网络资源工作台.blend'
 if not actor.exists():actor=resource/'blender/vroid_hair_male_网络动作整合.blend'
 if actor.exists():os.environ['BLENDER_MCP_INITIAL_BLEND']=str(actor)
 args+=['--python-exit-code','1','--python',str(P/'tools/headless_mcp_bridge.py')]
 log=(P/'checks/bridge_auto.log').open('ab')
 worker=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0),env=os.environ.copy())
 for _ in range(200):
  if listening():break
  if worker.poll() is not None:raise SystemExit('Background Blender failed; inspect checks/bridge_auto.log')
  time.sleep(.1)
 else:raise SystemExit('Background Blender did not become ready in 20 seconds')
from blender_mcp.server import main
sys.argv=[sys.argv[0]]
main()
