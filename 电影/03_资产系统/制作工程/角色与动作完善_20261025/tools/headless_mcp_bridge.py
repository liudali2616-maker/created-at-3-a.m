"""Main-thread adapter for upstream MCP for Blender in an isolated background job.

The upstream add-on uses UI timers, which are unavailable in background mode.
Only its socket scheduling is replaced here; command dispatch and all Blender
operations remain upstream BlenderMCPServer methods. No desktop input is used.
"""
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback

import bpy

ROOT = Path(__file__).resolve().parent.parent
STOP = ROOT / "checks" / "stop_bridge"
HOST, PORT = "127.0.0.1", 19876


def main():
    assert bpy.app.background, "This adapter is for background Blender only"
    os.environ["DISABLE_TELEMETRY"] = "true"
    spec = importlib.util.spec_from_file_location(
        "blender_mcp", ROOT / "vendor" / "blender-mcp" / "addon.py"
    )
    addon = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = addon
    spec.loader.exec_module(addon)
    addon.register()
    vrm_path=Path(r'E:\AI_Train\BlenderAddons')
    if (vrm_path/'io_scene_vrm/__init__.py').exists():
        sys.path.insert(0,str(vrm_path))
        bpy.ops.preferences.addon_enable(module='io_scene_vrm')
    # Explicit project tools survive --factory-startup without loading unrelated add-ons.
    for module_name in ('rigify', 'node_wrangler'):
        bpy.ops.preferences.addon_enable(module=module_name)
    project_addons = bpy.utils.user_resource('SCRIPTS', path='addons')
    if (Path(project_addons) / 'blenderkit' / '__init__.py').is_file():
        bpy.ops.preferences.addon_enable(module='blenderkit')
    project_extensions = Path(os.environ.get('BLENDER_USER_EXTENSIONS', ''))
    if (project_extensions / 'user_default/retarget/blender_manifest.toml').is_file():
        bpy.ops.preferences.addon_enable(module='bl_ext.user_default.retarget')
    extension_profile=ROOT.parent/'网络资源整合_20261025/checks/additional_blender54_plugins_installed.json'
    if extension_profile.is_file() and bpy.app.version >= (5,4,0):
        profile=json.loads(extension_profile.read_text(encoding='utf-8'))
        approved={'easyweight','mio3_copy_weight','corrective_shape_keys','pose_shape_keys','wiggle_bones','hair_bone_generator','camera_shakify','material_utilities','mesh_expression_retargeter','clothdrop_reborn'}
        for item in profile.get('plugins',[]):
            if item.get('enabled') and item['id'] in approved:
                bpy.ops.preferences.addon_enable(module='bl_ext.user_default.'+item['id'])
    initial=os.environ.get('BLENDER_MCP_INITIAL_BLEND')
    if initial and Path(initial).is_file():
        bpy.ops.wm.open_mainfile(filepath=initial,load_ui=False,use_scripts=False)
    bridge = addon.BlenderMCPServer(host=HOST, port=PORT)
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind((HOST, PORT))
    listener.listen(4)
    listener.settimeout(1.0)
    info = {
        "pid": os.getpid(), "host": HOST, "port": PORT,
        "blender": bpy.app.version_string, "background": True,
        "source": "ahujasid/mcp-for-blender", "scheduler": "local main-thread adapter",
        "telemetry_disabled": True, "desktop_input": False,
    }
    (ROOT / "checks" / "bridge_runtime.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("MCP_BRIDGE_READY " + json.dumps(info), flush=True)
    try:
        while not STOP.exists():
            try:
                client, _ = listener.accept()
            except socket.timeout:
                continue
            with client:
                client.settimeout(1.0)
                buffer = b""
                while not STOP.exists():
                    try:
                        chunk = client.recv(65536)
                    except socket.timeout:
                        continue
                    except (ConnectionError, OSError):
                        break
                    if not chunk:
                        break
                    buffer += chunk
                    if len(buffer) > 32 * 1024 * 1024:
                        raise ValueError("Command exceeds 32 MiB")
                    try:
                        command = json.loads(buffer.decode("utf-8"))
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        continue
                    buffer = b""
                    try:
                        reply = bridge.execute_command(command)
                    except Exception as exc:
                        traceback.print_exc()
                        reply = {"status": "error", "message": str(exc)}
                    try:
                        client.sendall(json.dumps(reply, ensure_ascii=False).encode("utf-8"))
                    except (ConnectionError, OSError):
                        break
    finally:
        listener.close()
        print("MCP_BRIDGE_STOPPED", flush=True)


if __name__ == "__main__":
    main()
