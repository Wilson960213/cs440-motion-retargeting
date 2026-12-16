"""Smoke-test a dedicated, temporary Blender process. Run with the MCP venv."""
import os, sys, tempfile, time, subprocess, asyncio
from pathlib import Path

def serve():
    import bpy, importlib.util
    addon, folder, port = sys.argv[sys.argv.index('--')+1:]
    spec = importlib.util.spec_from_file_location('cs440_local_addon', addon)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    server = module.BlenderMCPServer(host="127.0.0.1", port=int(port))
    server.start()
    assert server.running
    folder = Path(folder)
    end = time.monotonic()+70
    def shutdown():
        if (folder/'finish').exists() or time.monotonic()>end:
            server.stop()
            bpy.ops.wm.quit_blender()
            return None
        return .3
    bpy.app.timers.register(shutdown)
    (folder/'ready').touch()

async def check():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params=StdioServerParameters(command=sys.executable,args=['-m','blender_mcp'],
        env={k:os.environ[k] for k in ('BLENDER_HOST','BLENDER_PORT','DISABLE_TELEMETRY','TEMP','TMP','PATH','SYSTEMROOT','USERPROFILE') if k in os.environ})
    async with stdio_client(params) as (rx,tx):
        async with ClientSession(rx,tx) as s:
            await s.initialize()
            names=[t.name for t in (await s.list_tools()).tools]
            assert 'get_scene_info' in names, names
            result=await s.call_tool('get_scene_info',{})
            print(len(names),'MCP tools. Scene:',result.content[0].text[:600])
            assert not result.isError and result.content[0].text.startswith('Scene ')

def probe():
    import blender_mcp
    addon=Path(blender_mcp.__file__).parent/'bundled/addon.py'
    os.environ.update(DISABLE_TELEMETRY='true',BLENDER_HOST='127.0.0.1',BLENDER_PORT='19876')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        cmd=[sys.argv[1],'--factory-startup','--disable-autoexec']
        if len(sys.argv)>2: cmd.append(sys.argv[2])
        cmd+=['--python-exit-code','1','--python',str(Path(__file__).resolve()),'--',str(addon),tmp,'19876']
        p=subprocess.Popen(cmd)
        try:
            until=time.monotonic()+45
            while not (path/'ready').exists():
                if p.poll() is not None or time.monotonic()>until: raise RuntimeError('Blender did not start')
                time.sleep(.3)
            asyncio.run(asyncio.wait_for(check(),timeout=40))
        finally:
            (path/'finish').touch()
            p.wait(timeout=30)

if __name__=='__main__':
    if '--' in sys.argv: serve()
    else: probe()
