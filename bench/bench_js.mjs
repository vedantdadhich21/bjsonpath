import fs from "node:fs";
import { JSONPath } from "jsonpath-plus";

const q = process.argv[2];
const data = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const out = JSONPath({ path: q, json: data });
process.stdout.write(JSON.stringify(out));
