// Menjalankan stick-ps4.sculta lewat API Sculta, karena CLI versi npm tidak bisa load() file.
import { readFileSync, writeFileSync } from "node:fs";
import { execSync } from "node:child_process";
import { pathToFileURL } from "node:url";
const { loadSculta } = await import(pathToFileURL(execSync("npm root -g", { encoding: "utf8" }).trim() + "/sculta-3d/lib/index.mjs"));
const s = (await loadSculta()).createSession();
for (const f of ["bodi.obj", "kulit_atas.obj", "kulit_bawah.obj", "l1.obj", "l2.obj"]) s.insertAsset(f, readFileSync(f));
const o = s.eval(readFileSync("stick-ps4.sculta", "utf8"), { strict: true });
if (!o.ok) { console.error(o.text.slice(0, 1500)); process.exit(1); }
const p = Object.entries(o.parts), rusak = p.filter(([, v]) => !v.watertight || v.non_manifold_edges);
console.log(p.length, "part,", rusak.length, "tidak rapat,", Math.round(o.elapsed_ms), "ms", o.warnings.join("\n").slice(0, 900));
for (const e of ["glb", "stl"]) writeFileSync("stick-ps4." + e, s.exportSceneBytes(e));
