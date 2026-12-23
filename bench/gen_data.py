#!/usr/bin/env python3
"""Generate a deterministic nested JSON workload for JSONPath benchmarks."""
import json, random, sys, os

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "data.json"
    scale = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    rnd = random.Random(9535)
    cities = ["Berlin", "London", "Paris", "Tokyo", "New York", "Bengaluru", "Toronto", "Sydney", "Lisbon", "Austin"]
    roles = ["admin", "editor", "viewer", "billing", "support", "analyst"]
    cats = ["fiction", "reference", "technical", "history", "poetry", "children"]
    tags = ["fast", "json", "query", "cloud", "sre", "api", "data", "rust", "blood", "wasm"]
    services = ["checkout", "search", "auth", "billing", "catalog", "recommend", "notify", "gateway"]

    users_n = 140_000 * scale
    books_n = 12_000 * scale
    events_n = 110_000 * scale
    with open(out, "w", encoding="utf-8") as f:
        f.write('{"meta":{"name":"bjsonpath-bench","version":1,"generated_by":"gen_data.py"},"store":{"book":[')
        for i in range(books_n):
            if i: f.write(",")
            price = round(rnd.uniform(3, 60), 2)
            rec = {
                "category": cats[i % len(cats)],
                "author": f"Author {rnd.randrange(900)}",
                "title": f"Book {i:06d}",
                "price": price,
                "isbn": f"978-0-{rnd.randrange(10**9):09d}",
                "tags": [tags[rnd.randrange(len(tags))], tags[rnd.randrange(len(tags))]],
            }
            json.dump(rec, f, ensure_ascii=False, separators=(",", ":"))
        f.write(']},"users":[')
        for i in range(users_n):
            if i: f.write(",")
            rec = {
                "id": i,
                "name": f"User {i:07d}",
                "email": f"user{i}@example.com",
                "active": (i % 5 != 0),
                "age": rnd.randrange(18, 75),
                "city": cities[rnd.randrange(len(cities))],
                "roles": [roles[rnd.randrange(len(roles))], roles[rnd.randrange(len(roles))]],
                "address": {"zip": f"{rnd.randrange(100000):05d}", "country": ["DE", "GB", "FR", "JP", "US", "IN", "CA", "AU", "PT"][i % 9]},
                "orders": [
                    {"sku": f"SKU-{rnd.randrange(5000):04d}", "qty": rnd.randrange(1, 6), "total": round(rnd.uniform(5, 900), 2)},
                    {"sku": f"SKU-{rnd.randrange(5000):04d}", "qty": rnd.randrange(1, 6), "total": round(rnd.uniform(5, 900), 2)},
                ],
            }
            json.dump(rec, f, ensure_ascii=False, separators=(",", ":"))
        f.write('],"events":[')
        for i in range(events_n):
            if i: f.write(",")
            rec = {
                "type": ["purchase", "view", "error", "signup", "refund"][i % 5],
                "ts": 1766000000 + i,
                "level": ["info", "warn", "error", "debug"][i % 4],
                "message": f"event {i} processed",
                "payload": {
                    "service": services[rnd.randrange(len(services))],
                    "latency_ms": rnd.randrange(5, 1500),
                    "region": ["us-east", "us-west", "eu-central", "ap-south", "ap-northeast"][i % 5],
                    "tags": [tags[rnd.randrange(len(tags))], tags[rnd.randrange(len(tags))]],
                },
            }
            json.dump(rec, f, ensure_ascii=False, separators=(",", ":"))
        f.write("]}")
    size = os.path.getsize(out)
    print(f"wrote {out}: {size/1e6:.1f} MB ({users_n} users, {books_n} books, {events_n} events)")

if __name__ == "__main__":
    main()
