const fs = require("node:fs");
const jp = require("jsonpath");
const q = process.argv[2];
try {
  const data = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
  const out = jp.query(data, q);
  process.stdout.write(JSON.stringify(out));
} catch (e) {
  process.stderr.write(`error: ${e.name}: ${e.message}\n`);
  process.exit(2);
}
