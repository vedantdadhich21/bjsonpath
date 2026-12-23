#!/usr/bin/env python3
"""Median wall-clock benchmark: bjsonpath vs Python jsonpath-ng vs Node jsonpath-plus.

Setup (from bench/):
    python3 -m venv .venv && .venv/bin/pip install jsonpath-ng
    npm install jsonpath-plus
    python3 gen_data.py data.json 1
    python3 run_bench.py
"""
import json, os, statistics, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BIN = os.environ.get("BJSONPATH", os.path.join(ROOT, "bjsonpath"))
PY = os.path.join(HERE, ".venv", "bin", "python")
PY_SCRIPT = os.path.join(HERE, "bench_py.py")
JS_SCRIPT = os.path.join(HERE, "bench_js.mjs")
DATA = os.environ.get("DATA", os.path.join(HERE, "data.json"))
QUERIES = os.path.join(HERE, "queries_final.json")
RESULTS = os.path.join(HERE, "results.json")

RUNS = {"blood": int(os.environ.get("BLOOD_RUNS", "5")),
        "python": int(os.environ.get("PY_RUNS", "2")),
        "node": int(os.environ.get("NODE_RUNS", "2"))}


def cmd_for(engine, selector):
    if engine == "blood":
        return [BIN, selector, DATA]
    if engine == "python":
        return [PY, PY_SCRIPT, selector, DATA]
    return ["node", JS_SCRIPT, selector, DATA]


def measure(engine, selector, capture=False):
    cmd = cmd_for(engine, selector)
    t0 = time.perf_counter()
    p = subprocess.run(cmd, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                       stderr=subprocess.PIPE)
    dt = time.perf_counter() - t0
    return dt, p


def main():
    queries = json.load(open(QUERIES))
    engines = os.environ.get("ENGINES", "blood,python,node").split(",")
    out = []
    for q in queries:
        row = {"id": q["id"], "selector": q["selector"], "engines": {}}
        print(f"\n== {q['id']}: {q['selector']}", flush=True)
        reference = None
        for eng in engines:
            dt, p = measure(eng, q["selector"], capture=True)
            if p.returncode != 0:
                print(f"  {eng:6s} FAILED rc={p.returncode}: {p.stderr.decode('utf-8', 'replace')[:200]}", flush=True)
                row["engines"][eng] = {"error": p.returncode}
                continue
            try:
                vals = json.loads(p.stdout)
                count = len(vals)
            except Exception as e:
                print(f"  {eng:6s} bad JSON: {e}", flush=True)
                row["engines"][eng] = {"error": str(e)}
                continue
            if reference is None:
                reference = vals
                same = True
            else:
                same = (vals == reference)
            times = [dt]
            for _ in range(max(0, RUNS[eng] - 1)):
                dt2, _ = measure(eng, q["selector"], capture=False)
                times.append(dt2)
            med = statistics.median(times)
            row["engines"][eng] = {"median_s": med, "runs_s": times, "count": count, "same": same}
            print(f"  {eng:6s} median {med:7.3f}s  ({count} results, matches blood: {same})", flush=True)
        if "blood" in row["engines"] and "median_s" in row["engines"]["blood"]:
            b = row["engines"]["blood"]["median_s"]
            for eng in ("python", "node"):
                if eng in row["engines"] and "median_s" in row["engines"][eng]:
                    row["engines"][eng]["speedup_vs_blood"] = row["engines"][eng]["median_s"] / b
        out.append(row)
        json.dump(out, open(RESULTS, "w"), indent=1)
    print("\n=== SUMMARY (median wall, end-to-end CLI) ===")
    print(f"{'query':28s} {'blood':>9s} {'python':>9s} {'py/bf':>8s} {'node':>9s} {'node/bf':>8s}")
    for r in out:
        e = r["engines"]
        b = e.get("blood", {}).get("median_s")
        py = e.get("python", {}).get("median_s")
        js = e.get("node", {}).get("median_s")
        print(f"{r['id']:28s} {b if b else 0:9.3f} {py if py else 0:9.3f} {(py/b if py and b else 0):8.1f} {js if js else 0:9.3f} {(js/b if js and b else 0):8.1f}")


if __name__ == "__main__":
    main()
