#!/usr/bin/env python3
"""Summarize suite_results.json: coverage, mismatches, and speedups over common cases."""
import json, math, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.environ.get("RESULTS", os.path.join(HERE, "suite_results.json"))
OUT = os.environ.get("SUMMARY", os.path.join(HERE, "suite_summary.json"))
ENGINES = ["blood", "python_ng", "python_jsonpath", "node_plus", "node_jsonpath",
           "java_jayway", "go_ojg", "go_theory", "rust_serde_json_path"]


def geo(vals):
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def main():
    r = json.load(open(RESULTS))
    cases = list(r)
    common = [k for k in cases if all(r[k]["engines"].get(e, {}).get("ok") for e in ENGINES)]
    summary = {"cases": len(cases), "common_cases": len(common), "engines": {}, "categories": {}}
    coverage = {}
    for e in ENGINES:
        ok = sum(1 for k in cases if r[k]["engines"].get(e, {}).get("ok"))
        diff = sum(1 for k in cases if "error" not in r[k]["engines"].get(e, {}) and r[k]["engines"].get(e, {}).get("ok") is False)
        err = sum(1 for k in cases if "error" in r[k]["engines"].get(e, {}))
        coverage[e] = {"ok": ok, "diff": diff, "error": err}
    all_blood = sum(r[k]["engines"]["blood"]["median_s"] for k in cases if r[k]["engines"]["blood"].get("median_s") is not None)
    for e in ENGINES:
        b = [r[k]["engines"]["blood"]["median_s"] for k in common]
        x = [r[k]["engines"][e]["median_s"] for k in common]
        summary["engines"][e] = {
            "coverage": coverage[e],
            "common_total_s": sum(x),
            "blood_total_on_common_s": sum(b),
            "total_speedup": sum(x) / sum(b),
            "geo_speedup": geo([xx / bb for bb, xx in zip(b, x)]),
            "median_speedup": statistics.median([xx / bb for bb, xx in zip(b, x)]),
            "min_speedup": min(xx / bb for bb, xx in zip(b, x)),
            "max_speedup": max(xx / bb for bb, xx in zip(b, x)),
        }
    cats = sorted(set(r[k]["category"] for k in cases))
    for cat in cats:
        ks = [k for k in common if r[k]["category"] == cat]
        if not ks:
            continue
        row = {"cases": len(ks), "blood_total_s": sum(r[k]["engines"]["blood"]["median_s"] for k in ks)}
        for e in ENGINES[1:]:
            row[e] = geo([r[k]["engines"][e]["median_s"] / r[k]["engines"]["blood"]["median_s"] for k in ks])
        summary["categories"][cat] = row
    summary["blood_all_cases_total_s"] = all_blood
    json.dump(summary, open(OUT, "w"), indent=1)

    print(f"cases={len(cases)} common_all_ok={len(common)}  blood_all_cases_total={all_blood:.3f}s\n")
    print("COVERAGE")
    for e in ENGINES:
        c = coverage[e]
        print(f"  {e:16s} ok={c['ok']:2d} diff={c['diff']:2d} error={c['error']:2d}")
    print("\nSPEEDUP VS BLOOD (common cases, lower time is better)")
    print(f"{'engine':16s} {'total_s':>8s} {'total_x':>8s} {'geo_x':>7s} {'med_x':>7s} {'min_x':>7s} {'max_x':>7s}")
    for e in ENGINES:
        s = summary["engines"][e]
        print(f"{e:16s} {s['common_total_s']:8.3f} {s['total_speedup']:8.2f} {s['geo_speedup']:7.2f} {s['median_speedup']:7.2f} {s['min_speedup']:7.2f} {s['max_speedup']:7.2f}")
    print("\nGEO SPEEDUP BY CATEGORY (engine time / blood time)")
    print(f"{'category':16s} {'n':>2s} " + " ".join(f"{e[:9]:>9s}" for e in ENGINES[1:]))
    for cat, row in summary["categories"].items():
        print(f"{cat:16s} {row['cases']:2d} " + " ".join(f"{row[e]:9.2f}" for e in ENGINES[1:]))


if __name__ == "__main__":
    main()
