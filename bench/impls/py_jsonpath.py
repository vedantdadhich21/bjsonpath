#!/usr/bin/env python3
"""python-jsonpath (jg-rp): read file, parse JSON, query, print compact JSON array."""
import json, sys
from jsonpath import JSONPathEnvironment

def main():
    q = sys.argv[1]
    with open(sys.argv[2], "r", encoding="utf-8") as f:
        data = json.load(f)
    try:
        env = JSONPathEnvironment()
        out = env.compile(q).findall(data)
    except Exception as e:
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    json.dump(out, sys.stdout, ensure_ascii=False, separators=(",", ":"))
    return 0

if __name__ == "__main__":
    sys.exit(main())
