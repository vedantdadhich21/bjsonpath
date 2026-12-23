#!/usr/bin/env python3
"""jsonpath-ng CLI: same work as bjsonpath (read file, parse JSON, query, print JSON array)."""
import json, sys
from jsonpath_ng.ext import parse

def main():
    q = sys.argv[1]
    with open(sys.argv[2], "r", encoding="utf-8") as f:
        data = json.load(f)
    expr = parse(q)
    out = [m.value for m in expr.find(data)]
    json.dump(out, sys.stdout, ensure_ascii=False, separators=(",", ":"))

if __name__ == "__main__":
    main()
