# Benchmarks

Two separate benchmarks live here:

1. **Broad suite** (`gen_suite.py`, `suite_queries.json`, `run_suite.py`, `summarize_suite.py`) — 50 query×dataset cases across 3 documents and 9 implementations. This is the basis for every claim in the main README.
2. **Large-document stress test** (`gen_data.py`, `queries_final.json`, `run_bench.py`) — 12 queries on one 58.9 MB document, comparing Blood, Python `jsonpath-ng`, and Node `jsonpath-plus`. Supplementary scaling data only.

## Broad suite setup

Machine: Apple M1 (8 GB), macOS 27.

| Engine | Version |
|---|---|
| **bjsonpath** | Blood 0.0.20, `blood build --release --opt 3` |
| Python `jsonpath-ng` | 1.18.0 (Python 3.13.5) |
| Python `python-jsonpath` | 2.4.1 |
| Node `jsonpath-plus` | 11.3.0 (Node 22.22.2) |
| Node `jsonpath` | 1.3.0 |
| Java Jayway `json-path` | 2.9.0 (OpenJDK 23.0.2) |
| Go `ohler55/ojg` | 1.28.10 (Go 1.27.5) |
| Go `theory/jsonpath` | 0.20.0 |
| Rust `serde_json_path` | 0.7.2 (Rust 1.100.1, release + LTO) |

Datasets generated deterministically by `gen_suite.py`:

| Dataset | Size | Shape |
|---|---:|---|
| `medium.json` | 12.71 MB | `store.book[]`, `users[]` (nested address + orders), `events[]` (nested payload/tags) |
| `catalog.json` | 12.02 MB | `products[]` (nested dimensions, supplier, stock[]), `regions{}` map, `collections{}` map |
| `numeric.json` | 5.77 MB | numeric `series[][]`, `matrix[][]`, `points[]`, `values[]` |

50 cases across 8 categories: plain paths (9), wildcards (6), slices (1), unions (3), recursive descent (5), filters (8), nested filters (3), recursive filters (6). Full list: `suite_queries.json`.

### Method

- End-to-end CLI wall time per case: process start + read file + parse JSON + compile/run query + write JSON.
- One captured verification run per engine per case; output must match `bjsonpath` exactly (for 3 object-wildcard cases, where RFC 9535 does not stipulate member order, results are compared as sorted canonical-JSON multisets).
- Timing runs discard stdout. Median of 3 runs for Blood, 2 runs for every other engine.
- The comparison uses the **41 cases where all 9 engines produced identical output**. Raw data: `suite_results.json`; aggregated: `suite_summary.json`.

### Coverage on the 50 cases

| Engine | Matched | Different output | Error / unsupported |
|---|---:|---:|---:|
| **bjsonpath** | **50** | 0 | 0 |
| Python `python-jsonpath` | 50 | 0 | 0 |
| Go `ojg/jp` | 50 | 0 | 0 |
| Go `theory/jsonpath` | 50 | 0 | 0 |
| Rust `serde_json_path` | 50 | 0 | 0 |
| Python `jsonpath-ng` | 48 | 0 | 2 |
| Node `jsonpath-plus` | 47 | 3 | 0 |
| Node `jsonpath` | 47 | 1 | 2 |
| Java Jayway | 42 | 5 | 3 |

Other-implementation limitations observed:

- Java Jayway 2.9.0 ignores slice steps (`users[100:20000:7]` returns all 19,900 elements instead of 2,843), does not support reverse slices or `?!(...)`, and a two-name union (`users[0]['name','email']`) returns one value.
- Node `jsonpath-plus`: `?!(...)` yields 0 results; negative index `[-1]` yields 0.
- Node `jsonpath`: lexical error on `?!(...)`; negative index `[-1]` yields 0.
- Python `jsonpath-ng`: parser error on `?!(...)`.

### Speed on the 41 common cases

| Engine | Total time | Total speedup vs Blood | Geometric-mean speedup | Median speedup | Min / Max case |
|---|---:|---:|---:|---:|---:|
| **bjsonpath** | **1.301 s** | 1.00× | 1.00× | 1.00× | — |
| Rust `serde_json_path` | 3.570 s | 2.75× | 2.62× | 2.86× | 1.65× / 4.76× |
| Go `ojg/jp` | 7.543 s | 5.80× | 3.94× | 3.23× | 2.06× / 30.60× |
| Node `jsonpath-plus` | 8.876 s | 6.82× | 4.69× | 3.57× | 2.92× / 34.39× |
| Go `theory/jsonpath` | 9.919 s | 7.63× | 7.53× | 7.65× | 5.76× / 10.53× |
| Java Jayway | 12.477 s | 9.59× | 9.13× | 8.42× | 6.62× / 28.18× |
| Node `jsonpath` | 13.587 s | 10.45× | 6.54× | 3.98× | 3.25× / 118.39× |
| Python `jsonpath-ng` | 32.449 s | 24.95× | 12.78× | 9.14× | 4.70× / 92.78× |
| Python `python-jsonpath` | 55.367 s | 42.57× | 21.78× | 16.12× | 5.71× / 168.52× |

`bjsonpath` finishes all 50 cases in **1.556 s** total.

### Geometric-mean speedup by category

| Category | Cases | py `jsonpath-ng` | py `python-jsonpath` | Node `jsonpath-plus` | Node `jsonpath` | Java Jayway | Go `ojg` | Go `theory` | Rust `serde_json_path` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Plain path | 9 | 5.74× | 9.76× | 3.35× | 3.74× | 7.83× | 3.09× | 7.81× | 2.64× |
| Wildcard | 6 | 7.29× | 10.86× | 3.53× | 12.22× | 8.32× | 2.81× | 7.19× | 2.40× |
| Slice | 1 | 5.74× | 10.66× | 3.45× | 3.69× | 6.97× | 3.46× | 8.29× | 2.87× |
| Union | 3 | 5.34× | 8.86× | 3.26× | 3.69× | 7.84× | 2.85× | 7.57× | 2.53× |
| Recursive descent | 5 | 43.26× | 58.50× | 4.87× | 8.01× | 9.68× | 3.51× | 7.96× | 2.74× |
| Filter | 8 | 9.42× | 19.27× | 3.65× | 5.73× | 9.95× | 3.02× | 6.97× | 2.41× |
| Nested filter | 3 | 10.99× | 21.08× | 3.46× | 5.18× | 7.97× | 3.35× | 6.72× | 2.82× |
| Recursive filter | 6 | 77.05× | 135.15× | 20.62× | 13.38× | 12.96× | 16.28× | 8.20× | 2.92× |

Rust `serde_json_path` is the closest competitor in every category (2.4–2.9× slower than Blood).

### Reproduce

```sh
sh bench/impls/setup.sh        # downloads jars/modules, builds Go/Java/Rust harnesses; needs java, javac, go, node, npm, python3, cargo
cd bench
python3 gen_suite.py suite     # ~30 MB of JSON
python3 run_suite.py           # writes suite_results.json
python3 summarize_suite.py     # writes suite_summary.json
```

## Large-document stress test (supplementary)

`gen_data.py data.json 1` creates one 58.9 MB document; `run_bench.py` runs 12 queries against Blood, Python `jsonpath-ng` 1.18.0, and Node `jsonpath-plus` 11.3.0 (same end-to-end methodology, medians of 5/2/2 runs). Results are in `results.json`. The top median was **95.3×** vs `jsonpath-ng` on `$..[?(@.age > 30 && @.address.country == 'IN' && @.active == true)].name`; total suite time is not representative of the broad mix, which is why the 50-case suite above is the primary benchmark.
