// Reads one visit per line on stdin and prints what the device's ADAPT makes of it, so the test can compare it with the server's.
import { createInterface } from "node:readline"; import { readFileSync } from "node:fs";
const A = await import(process.argv[2]); A.load(JSON.parse(readFileSync(process.argv[3], "utf8")));
for await (const line of createInterface({ input: process.stdin })) { if (!line) continue; const { entries, visit, say } = JSON.parse(line), got = A.sort(entries, visit), q = A.ask(got, visit); process.stdout.write(JSON.stringify(say ? [got, q, A.draft(entries, say, visit)] : [got, q]) + "\n"); }
