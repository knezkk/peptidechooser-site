"""The pack's browser and link tests against a layered build (release R1, 4 Dec 2026).

PV_ROOT=<dist> python3 tests/run_tests.py <dist> [name ...]   (needs Playwright for Python; a server on :8765 for ic, gq)

Runs ctest, pltest, linkcheck, gst, mm5, ic and gq with the assistant's paths pointed here: rootsrv.py from this folder,
the site folder = <dist>, the system Chrome left out (Playwright's own Chromium), localhost:8090 -> localhost:8765."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
dist = os.path.abspath(sys.argv[1])
names = sys.argv[2:] or ["linkcheck", "ctest", "pltest", "gst", "mm5", "ic", "gq"]
src = {"ctest": "../js-src/ctest.py", "pltest": "../js-src/pltest.py"}
tmp = tempfile.mkdtemp(prefix="pv_tests_")
subs = [("/home/claude/rootsrv.py", os.path.join(HERE, "rootsrv.py")), ("/home/claude/s8090", dist),
        ("/home/claude/shots48", os.path.join(tmp, "shots")), ('executable_path="/usr/bin/google-chrome", ', ""),
        ("executable_path='/usr/bin/google-chrome',", ""), ("http://localhost:8090", "http://localhost:8765"),
        ("'/tmp/", f"'{tmp}/"), ('"/tmp/', f'"{tmp}/'), ("f'/tmp/", f"f'{tmp}/"), ('f"/tmp/', f'f"{tmp}/')]
env = dict(os.environ, PV_ROOT=dist)
for n in names:
    s = open(os.path.join(HERE, src.get(n, n + ".py")), encoding="utf-8").read()
    for a, b in subs:
        s = s.replace(a, b)
    p = os.path.join(tmp, n + ".py")
    open(p, "w", encoding="utf-8").write(s)
    print(f"===== {n}", flush=True)
    r = subprocess.run([sys.executable, p], env=env, cwd=tmp)
    print(f"===== {n} exit {r.returncode}", flush=True)
