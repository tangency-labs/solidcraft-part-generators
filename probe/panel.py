"""Screenshots of the Parts Library panel of an installed library, with its ready-made parts and without them (NOT to be merged)."""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
app, root, out = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
out.mkdir(parents=True, exist_ok=True)
TOKEN, PORT, DISP, HOME = "p1" + "ab12cd34" * 7 + "ef", 47381, ":281", Path("/tmp/demo")
def call(method, params=None):
    with socket.create_connection(("127.0.0.1", PORT), timeout=90) as s:
        s.sendall((json.dumps({"id": 1, "token": TOKEN, "method": method, "params": params or {}}) + "\n").encode())
        b = b""
        while not b.endswith(b"\n"):
            c = s.recv(65536)
            if not c: break
            b += c
    return json.loads(b)
env = dict(os.environ, DISPLAY=DISP, HOME=str(HOME), XDG_CONFIG_HOME=f"{HOME}/config", XDG_DATA_HOME=f"{HOME}/data", XDG_CACHE_HOME=f"{HOME}/cache",
           XDG_STATE_HOME=f"{HOME}/state", SOLIDCRAFT_CONTROL_TOKEN=TOKEN, GDK_BACKEND="x11", LIBGL_ALWAYS_SOFTWARE="1")
for d in ("config", "data", "cache", "state"): (HOME / d).mkdir(parents=True, exist_ok=True)
xv = subprocess.Popen(["Xvfb", DISP, "-screen", "0", "1280x800x24", "-nolisten", "tcp"])
time.sleep(2)
p = subprocess.Popen(["dbus-run-session", "--", app, "--control", str(PORT), "--new-instance"], env=env,
                     stdout=open(out / "app.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def shot(name, folder, sub=None):
    q = {"folder": str(folder), "open": True, "size": "medium"} | ({"subfolder": sub} if sub else {})
    print(name, json.dumps(call("ui.library", q))[:600], flush=True)
    time.sleep(12)
    subprocess.run(["import", "-window", "root", str(out / f"{name}.png")], env=env, check=True)
try:
    for _ in range(90):
        try: call("ui.prefs", {"language": "en", "show_donate_button": False, "show_discord_button": False}); break
        except OSError: time.sleep(1)
    time.sleep(5)
    print("panel", json.dumps(call("engine.execute", {"command": "view.parts_library", "params": {"visible": True}}))[:300])
    bare = root.parent / "bare"
    shutil.copytree(root, bare, ignore=lambda d, names: [n for n in names if Path(d).name == "Catalog parts" and n not in ("Generators", "README.md", "LICENSE")])
    shot("1-generators-only", bare, "Catalog parts")
    shot("2-one-part-each", root, "Catalog parts")
    vendors = sorted(d.name for d in (root / "Catalog parts").iterdir() if d.is_dir() and d.name != "Generators")
    print(vendors)
    shot("3-vendor", root, f"Catalog parts/{vendors[-1]}")
    family = sorted((root / "Catalog parts" / vendors[-1]).iterdir())[0].name
    shot("4-family", root, f"Catalog parts/{vendors[-1]}/{family}")
finally:
    try: os.killpg(p.pid, signal.SIGTERM)
    except ProcessLookupError: pass
    xv.terminate()
