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
    from PIL import Image
    import io, hashlib, zipfile
    def wiggle(name):
        for i in range(40):
            subprocess.run(["xdotool", "mousemove", str(700 + i * 5), "300"], env=env, check=True); time.sleep(0.5)
        subprocess.run(["import", "-window", "root", str(out / f"{name}.png")], env=env, check=True)
    top = root / "Catalog parts"
    # the same designs with the picture in full color, as SolidCraft writes it
    twin = root.parent / "twin" / "twin"; twin.mkdir(parents=True)
    for q in sorted(top.glob("SKF/*/*.sc"))[:4]:
        shutil.copy(q, twin / f"{q.stem}-palette.sc")
        with zipfile.ZipFile(q) as a, zipfile.ZipFile(twin / f"{q.stem}-full.sc", "w") as z:
            im = io.BytesIO(); Image.open(io.BytesIO(a.read("cache/thumbnail.png"))).convert("RGBA").save(im, "PNG"); im = im.getvalue()
            for i in a.infolist():
                d = a.read(i)
                if i.filename == "cache/thumbnail.png": d = im
                if i.filename == "cache/thumbnail.json": d = json.dumps(json.loads(d) | {"payload": hashlib.sha256(im).hexdigest()}).encode()
                z.writestr(i, d)
    shot("5-twins-still", root.parent / "twin", "twin"); wiggle("5-twins-mouse")
    for n, sub in (("6-skf", "SKF/ACBB ball-bearing"), ("7-misumi", "MISUMI/" + sorted(d.name for d in (top / "MISUMI").iterdir() if d.is_dir())[0]), ("8-hiwin", "HIWIN/" + sorted(d.name for d in (top / "HIWIN").iterdir() if d.is_dir())[0])):
        shot(n + "-still", root, f"Catalog parts/{sub}"); wiggle(n + "-mouse")
finally:
    try: os.killpg(p.pid, signal.SIGTERM)
    except ProcessLookupError: pass
    xv.terminate()
