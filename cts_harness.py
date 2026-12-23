#!/usr/bin/env python3
"""Run the official RFC 9535 JSONPath Compliance Test Suite against ./bjsonpath."""
import json, os, subprocess, sys, collections, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "bjsonpath")
CTS = os.environ.get("CTS", os.path.join(HERE, "cts", "cts.json"))

def query_args(selector, paths=False):
    """Selectors with NUL bytes cannot be argv; pass those through a temp file."""
    args = [BIN]
    if paths:
        args.append("--paths")
    if "\x00" in selector:
        fd, path = tempfile.mkstemp(prefix="bjsonpath-sel-")
        with os.fdopen(fd, "wb") as f:
            f.write(selector.encode("utf-8"))
        args += ["--query-file", path]
    else:
        args.append(selector)
    return args

def run(selector, document, paths=False):
    args = query_args(selector, paths)
    data = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    p = subprocess.run(args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if "--query-file" in args:
        os.unlink(args[-1])
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

def matches_got(got, expected):
    """Exact ordered nodelist comparison (JSON numbers compare by value)."""
    return got == expected

def main():
    tests = json.load(open(CTS, encoding="utf-8"))["tests"]
    passed = 0
    failed = []
    by_tag = collections.defaultdict(lambda: [0, 0])
    for t in tests:
        name = t["name"]
        sel = t["selector"]
        tags = t.get("tags", [])
        if t.get("invalid_selector"):
            # fast path: --validate avoids needing a document
            args = query_args(sel)
            args.append("--validate")
            p = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if "--query-file" in args:
                os.unlink(args[args.index("--query-file") + 1])
            ok = p.returncode != 0
            detail = "" if ok else "accepted invalid selector"
        else:
            doc = t["document"]
            code, out, err = run(sel, doc, paths=False)
            if code != 0:
                ok = False
                detail = f"exit {code}: {err.strip()}"
            else:
                try:
                    got = json.loads(out)
                except Exception as e:
                    ok = False
                    detail = f"bad JSON output {out!r}: {e}"
                else:
                    if "results" in t:
                        ok = any(matches_got(got, r) for r in t["results"])
                        detail = "" if ok else f"got {got!r}, expected one of {t['results']!r}"
                    else:
                        exp = t.get("result", [])
                        ok = matches_got(got, exp)
                        detail = "" if ok else f"got {got!r}, expected {exp!r}"
                    # normalized paths
                    if ok and "result_paths" in t or (ok and "results_paths" in t):
                        code2, out2, err2 = run(sel, doc, paths=True)
                        if code2 != 0:
                            ok = False
                            detail = f"paths exit {code2}: {err2.strip()}"
                        else:
                            try:
                                gotp = json.loads(out2)
                            except Exception as e:
                                ok = False
                                detail = f"bad paths JSON {out2!r}: {e}"
                            else:
                                if "results_paths" in t:
                                    ok = any(gotp == rp for rp in t["results_paths"])
                                    detail = "" if ok else f"paths got {gotp!r}, expected one of {t['results_paths']!r}"
                                else:
                                    ok = gotp == t["result_paths"]
                                    detail = "" if ok else f"paths got {gotp!r}, expected {t['result_paths']!r}"
        for tag in tags:
            by_tag[tag][1] += 1
            if ok:
                by_tag[tag][0] += 1
        if ok:
            passed += 1
        else:
            failed.append((name, sel, detail))
    print(f"PASS {passed}/{len(tests)}")
    for tag, (p, n) in sorted(by_tag.items()):
        print(f"  {tag:12s} {p}/{n}")
    if failed:
        print(f"\nFAILURES ({len(failed)}):")
        for name, sel, detail in failed[:40]:
            print(f"- {name}: {sel!r}\n    {detail}")
    if os.environ.get("DUMP_FAIL"):
        with open(os.environ["DUMP_FAIL"], "w", encoding="utf-8") as f:
            json.dump([{"name": n, "selector": s, "detail": d} for n, s, d in failed], f, ensure_ascii=False, indent=1)
    return 0 if not failed else 1

if __name__ == "__main__":
    sys.exit(main())
