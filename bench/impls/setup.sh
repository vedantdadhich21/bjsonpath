#!/bin/sh
# Install and build the competitor implementations used by bench/run_suite.py.
# Run from anywhere: sh bench/impls/setup.sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BENCH=$(dirname "$HERE")
mkdir -p "$HERE/lib" "$HERE/bin"

# Java: Jayway JsonPath 2.9.0 + its transitive dependencies.
for u in \
  https://repo1.maven.org/maven2/com/jayway/jsonpath/json-path/2.9.0/json-path-2.9.0.jar \
  https://repo1.maven.org/maven2/net/minidev/json-smart/2.5.1/json-smart-2.5.1.jar \
  https://repo1.maven.org/maven2/net/minidev/accessors-smart/2.5.1/accessors-smart-2.5.1.jar \
  https://repo1.maven.org/maven2/org/ow2/asm/asm/9.7.1/asm-9.7.1.jar \
  https://repo1.maven.org/maven2/org/slf4j/slf4j-api/2.0.16/slf4j-api-2.0.16.jar; do
  f="$HERE/lib/$(basename "$u")"
  [ -f "$f" ] || curl -fsSL "$u" -o "$f"
done
javac -cp "$HERE/lib/*" -d "$HERE/bin" "$HERE/JpBench.java"

# Go: ojg/jp and theory/jsonpath.
(cd "$HERE/go" && go mod download && go build -o "$HERE/bin/go_ojg" ./ojg && go build -o "$HERE/bin/go_theory" ./theory)

# Python: jsonpath-ng and python-jsonpath.
cd "$BENCH"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q jsonpath-ng python-jsonpath

# Node: jsonpath-plus and jsonpath.
[ -d node_modules ] || npm install --silent jsonpath-plus jsonpath

# Rust: serde_json_path (RFC 9535). Needs cargo on PATH (rustup).
if command -v cargo >/dev/null 2>&1; then
  (cd "$HERE/rust" && cargo build --release && cp target/release/rust_serde_json_path "$HERE/bin/rust_serde_json_path")
else
  echo "warning: cargo not found; skipping Rust serde_json_path harness" >&2
fi

echo "competitor implementations ready"
