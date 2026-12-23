#!/usr/bin/env python3
"""Quick per-query timing + output equality check across engines."""
import json, os, subprocess, sys, time, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.environ.get("BJSONPATH", "/Users/vedantdadhich/bjsonpath/bjsonpath")
DATA = os.path.join(HERE, "data.json")
PY = os.path.join(HERE, ".venv", "bin", "python")
PY_SCRIPT = os.path.join(HERE, "bench_py.py")
JS_SCRIPT = os.path.join(HERE, "bench_js.mjs")

def run(cmd, timeout=300):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    dt = time.perf_counter() - t0
    return dt, p.returncode, p.stdout, p.stderr

def main():
    queries = json.load(open(os.path.join(HERE, "queries_final.json")))
    engines = sys.argv[1:] or ["blood", "py", "js"]
    for q in queries:
        print(f"\n== {q['id']}: {q['selector']}")
        outs = {}
        for eng in engines:
            if eng == "blood":
                cmd = [BIN, q["selector"], DATA]
            elif eng == "py":
                cmd = [PY, PY_SCRIPT, q["selector"], DATA]
            elif eng == "js":
                cmd = ["node", JS_SCRIPT, q["selector"], DATA]
            try:
                dt, rc, out, err = run(cmd)
            except subprocess.TimeoutExpired:
                print(f"  {eng:5s} TIMEOUT")
                continue
            outs[eng] = out
            try:
                vals = json.loads(out)
                summary = f"{len(vals)} results"
            except Exception:
                summary = f"bad-json/empty ({len(out)}B) rc={rc}"
            extra = ""
            if rc != 0:
                extra = " err=" + err.decode("utf-8", "replace").strip().splitlines()[-1][:100] if err.strip() else ""
            print(f"  {eng:5s} {dt:7.3f}s  {summary}{extra}")
        if "blood" in outs:
            for eng, out in outs.items():
                if eng == "blood":
                    continue
                try:
                    same = json.loads(out) == json.loads(outs["blood"])
                except Exception:
                    same = False
                print(f"  output {eng} == blood: {same}")
        sys.stdout.flush()

if __name__ == "__main__":
    main()
