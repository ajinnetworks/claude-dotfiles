// node seed.mjs <base> <keyFile> <seedFile>: placeholder keys (proxy injects real), missing nodes, missing combos. Idempotent.
import { readFileSync } from "node:fs"; import { execFileSync } from "node:child_process";
const [base, keyFile, seedFile] = process.argv.slice(2); const seed = JSON.parse(readFileSync(seedFile, "utf8"));
const h = { authorization: `Bearer ${JSON.parse(readFileSync(keyFile, "utf8")).key}`, "content-type": "application/json" };
const get = async (p) => (await fetch(`${base}${p}`, { headers: h })).json();
const post = (p, b) => fetch(`${base}${p}`, { method: "POST", headers: h, body: JSON.stringify(b) });
const addKey = (p) => execFileSync("omniroute", ["keys", "add", p, "--stdin"], { input: "proxy-injected" });
for (const p of seed.providers) addKey(p);
const nodes = (await get("/api/provider-nodes")).nodes || [];
for (const n of seed.nodes || []) {
  let node = nodes.find((x) => x.prefix === n.prefix);
  if (!node) { const r = await post("/api/provider-nodes", n); console.log(`node ${n.prefix}: HTTP ${r.status}`);
    if (!r.ok) { process.exitCode = 1; continue; } node = (await r.json()).node; }
  addKey(node.id);
}
const have = new Set(((await get("/api/combos")).combos || []).map((c) => c.name));
for (const c of seed.combos.filter((c) => !have.has(c.name))) {
  const r = await post("/api/combos", c); console.log(`combo ${c.name}: HTTP ${r.status}`); if (!r.ok) process.exitCode = 1;
}
