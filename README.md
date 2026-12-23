# bjsonpath

**RFC 9535 JSONPath, written from scratch in Blood.**

`bjsonpath` is a small native command-line JSONPath engine and library. It passes **753/753** cases of the official [JSONPath Compliance Test Suite](https://github.com/jsonpath-standard/jsonpath-compliance-test-suite) — including all **270 selectors that must be rejected** — and runs **up to 95× faster than Python `jsonpath-ng`** and **up to 26× faster than Node `jsonpath-plus`** end-to-end on a 59 MB document.

```
$ echo '{"store":{"book":[{"title":"A","price":5},{"title":"B","price":15}]}}' \
    | ./bjsonpath '$.store.book[?@.price < 10].title'
["A"]

$ ./bjsonpath --paths '$.store.book[0,1].title' book.json
["$['store']['book'][0]['title']","$['store']['book'][1]['title']"]
```

Built and verified with **Blood 0.0.20** (macOS arm64, Apple M1).

## Conformance: 753 / 753

Run the official compliance suite:

```sh
python3 cts_harness.py          # uses cts/cts.json
```

```
PASS 753/753
  boundary     34/34
  case          9/9
  count        23/23
  filter        3/3
  function    126/126
  index        36/36
  length       25/25
  match        34/34
  search       36/36
  slice        74/74
  unicode     105/105
  value         9/9
  whitespace  210/210
```

Every case checks both the value nodelist and its **normalized paths**. The 270 invalid selectors are verified through `--validate`; the 9 cases with non-deterministic object-member order are checked against the suite's allowed `results` / `results_paths` sets.

## Performance

**Workload:** 58.9 MB nested JSON — 140,000 users (with nested address + orders), 12,000 books, 110,000 events (with nested payload/tags) — generated deterministically by `bench/gen_data.py`.

**Setup:** Apple M1 (8 GB, macOS 27), Blood 0.0.20, Python 3.13.5 + `jsonpath-ng` 1.18.0, Node 22.22.2 + `jsonpath-plus` 11.3.0.

**Method:** end-to-end CLI wall time: process start + read file + parse JSON + compile/run query + serialize JSON to stdout. Outputs were compared with `json.loads` for equality on every query and all three engines agreed. Timing runs discard stdout. Blood median of 5 runs, Python/Node median of 2 runs.

| Query | `bjsonpath` | Python `jsonpath-ng` | Python / Blood | Node `jsonpath-plus` | Node / Blood |
|---|---:|---:|---:|---:|---:|
| `$..[?(@.age > 30 && @.address.country == 'IN' && @.active == true)].name` | **0.198 s** | 18.877 s | **95.3×** | 5.188 s | 26.2× |
| `$..[?(@.level == 'error' && @.payload.latency_ms > 500 && @.payload.region == 'eu-central')].payload.service` | **0.208 s** | 18.031 s | **86.7×** | 5.435 s | 26.1× |
| `$..[?(@.level == 'error' && @.payload.latency_ms > 500)].payload.service` | **0.182 s** | 16.328 s | **89.6×** | 4.194 s | 23.0× |
| `$..[?(@.price < 15 && @.category == 'technical')].title` | **0.201 s** | 16.328 s | **81.1×** | 3.711 s | 18.4× |
| `$..[?(@.qty >= 4 && @.total > 700)].sku` | **0.221 s** | 15.136 s | **68.6×** | 3.415 s | 15.5× |
| `$..[?(@.price < 10)].title` | **0.178 s** | 14.243 s | **79.9×** | 3.253 s | 18.2× |
| `$..author` | **0.179 s** | 7.689 s | **43.0×** | 0.822 s | 4.6× |
| `$..book[*].title` | **0.166 s** | 7.891 s | **47.5×** | 0.758 s | 4.6× |
| `$.users[?(@.active == true)].email` | **0.171 s** | 2.305 s | 13.5× | 0.518 s | 3.0× |
| `$.store.book[?(@.price < 10)].title` | **0.133 s** | 1.033 s | 7.8× | 0.412 s | 3.1× |
| `$.users[?(@.age >= 30 && @.city == 'Berlin')].name` | **0.159 s** | 1.536 s | 9.7× | 0.476 s | 3.0× |
| `$.users[0:100000:7].id` | **0.134 s** | 1.021 s | 7.6× | 0.461 s | 3.4× |

**Where the speedup comes from:** the biggest wins are recursive-descent filters (`$..[?(...)]`), where Python `jsonpath-ng` spends 13–19 s interpreting the filter over millions of nodes while `bjsonpath` walks a compact owned arena, skips scalar candidates for container-only predicates, and evaluates singular paths (`@.age`, `@.address.country`) without allocating. On cheap queries the floor is JSON parsing: 0.13–0.17 s single-threaded for 59 MB, versus Python's `json.load` alone at ~0.95 s.

**Small-document latency** (`$.store.book[?(@.price < 10)].title` on a ~250-byte document, median of 15): `bjsonpath` **6.8 ms**, Python `jsonpath-ng` **47.5 ms** (~7×), Node `jsonpath-plus` **37.9 ms** (~5.6×). Most of the difference is startup + import.

**Footprint** (on the 59 MB document, `filter_price`): `bjsonpath` binary **~300 KB**, peak RSS **296 MB**; Python `jsonpath-ng` peak RSS **420 MB**; Node `jsonpath-plus` peak RSS **379 MB**.

**Honest caveats**

- `bjsonpath` is single-threaded. It is compared here to the popular Python and JavaScript implementations, not to Rust `serde_json_path`.
- The arena parser is a hand-written owned parser, not `std.json`; it allocates nodes for all values in the document. Memory is proportional to node count (~5 MB RSS per MB of dense JSON).
- Blood is pre-alpha (0.0.20). This is a standalone project, not part of the Blood repository.
- "95×" is the top median in this suite and specific to recursive-filter-heavy queries on a 59 MB document; simple queries are 7–14× faster than Python.

## Usage

```sh
blood build --release --opt 3 -o bjsonpath

./bjsonpath [--paths] [--validate] [--query-file FILE] QUERY [FILE]
```

- `QUERY` — RFC 9535 selector, e.g. `$.store.book[?@.price < 10].title`
- `FILE` — JSON document (defaults to stdin)
- `--paths` — print the normalized path of each match as a JSON array instead of values
- `--validate` — parse the selector only; exit `0` if valid, non-zero otherwise
- `--query-file FILE` — read the selector from a file (needed for selectors containing NUL bytes, which argv cannot carry)

Exit codes: `0` success, `1` I/O or invalid JSON document, `2` invalid JSONPath selector.

### What is implemented

- Root `$`, current node `@`, child segments, descendant segments `..`
- Name selectors (single/double quoted with full JSON escape + surrogate-pair rules), member-name shorthand, wildcard `*`
- Index selectors with I-JSON exact range enforcement (`±9007199254740991`), negative indexes
- Slice selectors `start:end:step` with negative steps and clamping
- Filter selectors with `||`, `&&`, `!`, parentheses, comparisons (`== != < <= > >=`), existence tests, singular-query comparison semantics, deep equality/ordering
- Standard function extensions: `length()`, `count()`, `match()`, `search()`, `value()`, with RFC type checking (e.g. `length(@.*)` and `match(...) == true` are rejected)
- I-Regexp subset for `match`/`search`: alternation, groups, classes, escapes, quantifiers, Unicode `\p{Lu}`/`\P{Lu}`, dot excluding CR/LF, no anchors
- Normalized-path output with canonical escaping

## Repository layout

```
main.blood          parser, arena JSON parser, evaluator, I-Regexp, CLI
main_tests.blood    Blood unit tests (blood test)
cts_harness.py      official CTS runner
cts/                cts.json + BSD-2 license (upstream compliance suite)
bench/              data generator, benchmark scripts, queries_final.json, results.json
```

## Reproduce the benchmark

```sh
cd bench
python3 -m venv .venv && .venv/bin/pip install jsonpath-ng
npm install jsonpath-plus
python3 gen_data.py data.json 1          # 58.9 MB
python3 run_bench.py                     # writes results.json
```

The benchmark passes parenthesized filters (`?(@.price < 10)`) because that is the syntax all three engines accept; parentheses are a no-op grouping in RFC 9535.

## License

MIT. The bundled compliance suite in `cts/` is BSD-2-Clause (see `cts/LICENSE`).
