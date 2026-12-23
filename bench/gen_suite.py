#!/usr/bin/env python3
"""Generate three diverse JSON documents for the broad bjsonpath benchmark suite.

Usage: python3 gen_suite.py OUT_DIR
Writes medium.json (~13 MB), catalog.json (~10 MB), numeric.json (~8 MB).
Deterministic across runs.
"""
import json, os, random, sys


def gen_medium(path):
    rnd = random.Random(9535)
    users_n, books_n, events_n = 30_000, 3_000, 24_000
    cities = ["Berlin", "London", "Paris", "Tokyo", "New York", "Bengaluru", "Toronto", "Sydney", "Lisbon", "Austin"]
    roles = ["admin", "editor", "viewer", "billing", "support", "analyst"]
    cats = ["fiction", "reference", "technical", "history", "poetry", "children"]
    tags = ["fast", "json", "query", "cloud", "sre", "api", "data", "rust", "blood", "wasm"]
    services = ["checkout", "search", "auth", "billing", "catalog", "recommend", "notify", "gateway"]
    with open(path, "w", encoding="utf-8") as f:
        f.write('{"meta":{"name":"bjsonpath-suite-medium","version":1},"store":{"book":[')
        for i in range(books_n):
            if i: f.write(",")
            json.dump({
                "category": cats[i % len(cats)], "author": f"Author {rnd.randrange(900)}",
                "title": f"Book {i:06d}", "price": round(rnd.uniform(3, 60), 2),
                "isbn": f"978-0-{rnd.randrange(10**9):09d}",
                "tags": [tags[rnd.randrange(len(tags))], tags[rnd.randrange(len(tags))]],
            }, f, ensure_ascii=False, separators=(",", ":"))
        f.write(']},"users":[')
        for i in range(users_n):
            if i: f.write(",")
            json.dump({
                "id": i, "name": f"User {i:07d}", "email": f"user{i}@example.com",
                "active": (i % 5 != 0), "age": rnd.randrange(18, 75),
                "city": cities[rnd.randrange(len(cities))],
                "roles": [roles[rnd.randrange(len(roles))], roles[rnd.randrange(len(roles))]],
                "address": {"zip": f"{rnd.randrange(100000):05d}", "country": ["DE", "GB", "FR", "JP", "US", "IN", "CA", "AU", "PT"][i % 9]},
                "orders": [
                    {"sku": f"SKU-{rnd.randrange(5000):04d}", "qty": rnd.randrange(1, 6), "total": round(rnd.uniform(5, 900), 2)},
                    {"sku": f"SKU-{rnd.randrange(5000):04d}", "qty": rnd.randrange(1, 6), "total": round(rnd.uniform(5, 900), 2)},
                ],
            }, f, ensure_ascii=False, separators=(",", ":"))
        f.write('],"events":[')
        for i in range(events_n):
            if i: f.write(",")
            json.dump({
                "type": ["purchase", "view", "error", "signup", "refund"][i % 5],
                "ts": 1766000000 + i, "level": ["info", "warn", "error", "debug"][i % 4],
                "message": f"event {i} processed",
                "payload": {
                    "service": services[rnd.randrange(len(services))],
                    "latency_ms": rnd.randrange(5, 1500),
                    "region": ["us-east", "us-west", "eu-central", "ap-south", "ap-northeast"][i % 5],
                    "tags": [tags[rnd.randrange(len(tags))], tags[rnd.randrange(len(tags))]],
                },
            }, f, ensure_ascii=False, separators=(",", ":"))
        f.write("]}")


def gen_catalog(path):
    rnd = random.Random(4231)
    n = 38_000
    cats = ["electronics", "books", "home", "garden", "toys", "sports", "fashion", "auto"]
    tagpool = ["new", "sale", "eco", "pro", "bulk", "limited", "import", "local"]
    countries = ["DE", "GB", "FR", "JP", "US", "IN", "CA", "AU", "PT", "NL"]
    with open(path, "w", encoding="utf-8") as f:
        f.write('{"meta":{"name":"bjsonpath-suite-catalog","version":3,"currency":"EUR"},"products":[')
        for i in range(n):
            if i: f.write(",")
            json.dump({
                "id": i, "sku": f"CAT-{i:07d}", "name": f"Product {i:06d}",
                "category": cats[rnd.randrange(len(cats))], "price": round(rnd.uniform(2, 500), 2),
                "active": (i % 7 != 0), "rating": round(rnd.uniform(1, 5), 1),
                "tags": [tagpool[rnd.randrange(len(tagpool))], tagpool[rnd.randrange(len(tagpool))]],
                "dimensions": {"w": rnd.randrange(10, 300), "h": rnd.randrange(10, 300), "d": rnd.randrange(5, 120)},
                "supplier": {"name": f"Supplier {rnd.randrange(400):03d}", "country": countries[rnd.randrange(len(countries))], "rating": round(rnd.uniform(1, 5), 1)},
                "stock": [
                    {"warehouse": f"WH-{rnd.randrange(40):02d}", "qty": rnd.randrange(0, 120)},
                    {"warehouse": f"WH-{rnd.randrange(40):02d}", "qty": rnd.randrange(0, 120)},
                ],
            }, f, ensure_ascii=False, separators=(",", ":"))
        f.write('],"regions":{')
        for r in range(40):
            if r: f.write(",")
            name = ["north", "south", "east", "west"][r % 4] + f"-{r:02d}"
            json.dump(name, f)
            f.write(":")
            json.dump({
                "manager": f"Manager {r:02d}", "manager_email": f"manager{r}@example.org",
                "warehouses": [
                    {"id": f"WH-{r * 3 + j:02d}", "city": ["Berlin", "Paris", "Tokyo", "Austin", "Pune", "Lisbon"][(r + j) % 6], "stock": rnd.randrange(100, 5000), "active": (r + j) % 4 != 0}
                    for j in range(3)
                ],
            }, f, ensure_ascii=False, separators=(",", ":"))
        f.write('},"collections":{')
        for c in range(12):
            if c: f.write(",")
            json.dump(f"collection-{c:02d}", f)
            f.write(":")
            json.dump(sorted(rnd.sample(range(n), 600)), f, separators=(",", ":"))
        f.write("}}")


def gen_numeric(path):
    rnd = random.Random(7788)
    labels = ["hot", "cold", "warm", "idle"]
    with open(path, "w", encoding="utf-8") as f:
        f.write('{"meta":{"name":"bjsonpath-suite-numeric","rows":70000},"series":[')
        for s in range(6):
            if s: f.write(",")
            f.write("[")
            f.write(",".join(str(rnd.randrange(0, 1000)) for _ in range(60_000)))
            f.write("]")
        f.write('],"points":[')
        for i in range(70_000):
            if i: f.write(",")
            json.dump({"x": rnd.randrange(0, 1000), "y": rnd.randrange(0, 1000), "z": rnd.randrange(0, 100), "label": labels[rnd.randrange(len(labels))]}, f, separators=(",", ":"))
        f.write('],"matrix":[')
        for r in range(1200):
            if r: f.write(",")
            f.write("[")
            f.write(",".join(str(rnd.randrange(0, 100000)) for _ in range(100)))
            f.write("]")
        f.write('],"values":[')
        f.write(",".join(f"{rnd.uniform(0, 1):.6f}" for _ in range(100_000)))
        f.write("]}")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "suite"
    os.makedirs(out, exist_ok=True)
    for name, fn in [("medium", gen_medium), ("catalog", gen_catalog), ("numeric", gen_numeric)]:
        p = os.path.join(out, name + ".json")
        fn(p)
        print(f"wrote {p}: {os.path.getsize(p) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
