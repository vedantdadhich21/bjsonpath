#!/usr/bin/env python3
"""Broad multi-engine JSONPath benchmark suite.

Runs every query in suite_queries.json against its dataset with each implementation.
Verifies JSON output equality once, then times repeated invocations with stdout discarded.
"""
import json, math, os, statistics, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BIN = os.environ.get("BJSONPATH", os.path.join(ROOT, "bjsonpath"))
VENV_PY = os.environ.get("VENV_PY", os.path.join(HERE, ".venv", "bin", "python"))
IMPL_DIR = os.environ.get("IMPL_DIR", os.path.join(ROOT, "bench", "impls"))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(HERE, "suite"))
QUERIES = os.environ.get("QUERIES", os.path.join(HERE, "suite_queries.json"))
RESULTS = os.environ.get("RESULTS", os.path.join(HERE, "suite_results.json"))
RUNS = {
    "blood": int(os.environ.get("BLOOD_RUNS", "3")),
    "python_ng": int(os.environ.get("PY_RUNS", "2")),
    "python_jsonpath": int(os.environ.get("PY_RUNS", "2")),
    "node_plus": int(os.environ.get("NODE_RUNS", "2")),
    "node_jsonpath": int(os.environ.get("NODE_RUNS", "2")),
    "java_jayway": int(os.environ.get("JAVA_RUNS", "2")),
    "go_ojg": int(os.environ.get("GO_RUNS", "2")),
    "go_theory": int(os.environ.get("GO_RUNS", "2")),
    "rust_serde_json_path": int(os.environ.get("RUST_RUNS", "2")),
}
ALL_ENGINES = list(RUNS)

def engines():
    sel = os.environ.get("ENGINES", ",".join(ALL_ENGINES)).split(",")
    return [e for e in ALL_ENGINES if e in sel]

def cmd_for(engine, selector, data_path):
    if engine == "blood":
        return [BIN, selector, data_path]
    if engine == "python_ng":
        return [VENV_PY, os.path.join(HERE, "py_ng.py"), selector, data_path]
    if engine == "python_jsonpath":
        return [VENV_PY, os.path.join(HERE, "py_jsonpath.py"), selector, data_path]
    if engine == "node_plus":
        return ["node", os.path.join(HERE, "node_plus.mjs"), selector, data_path]
    if engine == "node_jsonpath":
        return ["node", os.path.join(HERE, "node_jsonpath.cjs"), selector, data_path]
    if engine == "java_jayway":
        cp = os.path.join(IMPL_DIR, "lib", "*") + ":" + os.path.join(IMPL_DIR, "bin")
        return ["java", "-cp", cp, "JpBench", selector, data_path]
    if engine == "go_ojg":
        return [os.path.join(IMPL_DIR, "bin", "go_ojg"), selector, data_path]
    if engine == "go_theory":
        return [os.path.join(IMPL_DIR, "bin", "go_theory"), selector, data_path]
    if engine == "rust_serde_json_path":
        return [os.path.join(IMPL_DIR, "bin", "rust_serde_json_path"), selector, data_path]
    raise ValueError(engine)

def run(cmd, capture, timeout):
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                           stderr=subprocess.PIPE, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, -1, b"", b"timeout"
    dt = time.perf_counter() - t0
    return dt, p.returncode, p.stdout if capture else b"", p.stderr

def main():
    cases = json.load(open(QUERIES))
    engs = engines()
    out = {}
    if os.path.exists(RESULTS):
        try:
            old = json.load(open(RESULTS))
            if os.environ.get("APPEND") == "1":
                out = old
        except Exception:
            pass
    # If only timing a subset that was already verified, reuse verification outputs stored in results.
    for ci, c in enumerate(cases):
        key = c["id"]
        data_path = os.path.join(DATA_DIR, c["dataset"] + ".json")
        row = out.get(key, {"id": key, "dataset": c["dataset"], "selector": c["selector"], "category": c["category"], "engines": {}})
        print(f"[{ci+1}/{len(cases)}] {key} ({c['dataset']}) {c['selector']}", flush=True)
        ref = None
        # Verify blood first
        verify = {}
        order = ["blood"] + [e for e in ALL_ENGINES if e != "blood"]
        for eng in order:
            if eng not in engs and eng in row["engines"] and "error" not in row["engines"][eng]:
                # reuse previous verification + timing if not selected now
                if ref is None and eng == "blood" and row["engines"][eng].get("value_count") is not None:
                    # cannot reconstruct values, but blood typically selected; skip
                    pass
                continue
            if eng not in engs:
                continue
            cmd = cmd_for(eng, c["selector"], data_path)
            res = run(cmd, True, 180)
            dt, rc, stdout, stderr = res
            if rc != 0:
                verify[eng] = {"error": (stderr or b"").decode("utf-8", "replace").strip()[:250], "rc": rc}
                continue
            try:
                vals = json.loads(stdout)
            except Exception as e:
                verify[eng] = {"error": f"bad json: {e}", "rc": rc}
                continue
            verify[eng] = {"vals": vals, "verify_s": dt}
        # If blood was not re-verified but other engines are, load reference? require blood always
        # Determine reference from blood in verify, else from previous? We'll always run blood.
        if "blood" not in verify:
            print("  WARNING: blood not run; cannot verify", flush=True)
            continue
        ref = verify["blood"]["vals"]
        for eng in engs:
            if eng not in verify:
                if "error" not in row["engines"].get(eng, {}):
                    row["engines"][eng] = {"error": "not run"}
                continue
            v = verify[eng]
            if "error" in v:
                row["engines"][eng] = {"error": v["error"], "rc": v.get("rc")}
                print(f"  {eng:15s} ERROR rc={v.get('rc')} {v['error'][:120]}", flush=True)
                continue
            vals = v["vals"]
            if c.get("unordered"):
                norm = lambda xs: sorted(json.dumps(x, ensure_ascii=False, separators=(",", ":"), sort_keys=True) for x in xs)
                same = (norm(vals) == norm(ref))
            else:
                same = (vals == ref)
            if eng == "blood":
                same = True
            times = []
            # time runs
            for _ in range(RUNS[eng]):
                t = run(cmd_for(eng, c["selector"], data_path), False, 180)
                if t[1] != 0:
                    times = []
                    break
                times.append(t[0])
            med = statistics.median(times) if times else None
            ev = {"ok": same, "value_count": len(vals), "median_s": med, "runs_s": times}
            if not same:
                ev["mismatch_sample"] = {"blood": ref[:3], "engine": vals[:3]}
            row["engines"][eng] = ev
            print(f"  {eng:15s} {'OK ' if same else 'DIFF'} n={len(vals):7d} median={med if med is not None else -1:.4f}s", flush=True)
        out[key] = row
        json.dump(out, open(RESULTS, "w"), indent=1)
    print("\nwrote", RESULTS)


if __name__ == "__main__":
    main()
