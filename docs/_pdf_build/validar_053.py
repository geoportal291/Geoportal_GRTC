# -*- coding: utf-8 -*-
"""Valida los JSONB de la migracion 053 y las formulas del cono de arena con mathjs."""
import json
import re
import subprocess
import os

BASE = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(BASE, "..", "..", "db", "migrations", "053_cono_arena_proctor_abc_cbr_variantes_lwd.sql")
sql = open(RUTA, encoding="utf-8").read()

bloques = re.findall(r"\$\$\n?(.*?)\$\$", sql, re.S)
print("bloques $$ encontrados:", len(bloques))
ok = 0
for i, b in enumerate(bloques):
    try:
        json.loads(b)
        ok += 1
    except Exception as e:
        print("JSONB %d INVALIDO: %s" % (i, e))
        print(repr(b[:120]))
print("JSONB validos: %d/%d" % (ok, len(bloques)))

# ---- Prueba de formulas del cono de arena con mathjs (mismo motor que la web) ----
cono_calc = None
for b in bloques:
    try:
        j = json.loads(b)
    except Exception:
        continue
    if isinstance(j, dict) and any(k.startswith("tables.cono_arena") for k in j):
        cono_calc = j
        break

if not cono_calc:
    print("NO se encontro config_calculos del cono de arena")
    raise SystemExit(1)

datos = {
    "peso_arena_frasco_lleno": 8000.0,
    "peso_arena_cono": 850.0,
    "peso_frasco_lleno_hueco": 6350.0,
    "peso_molde": 4200.0,
    "peso_molde_arena": 7280.0,
    "volumen_molde": 2124.0,
    "peso_suelo_hueco": 1095.0,
    "tara": 32.5,
    "tara_humedo": 512.8,
    "tara_seco": 462.3,
    "mds_referencia": 1.87,
}
scope_data = {"tables": {"cono_arena": {"muestra": dict(datos)}}, "results": {}}

js = """
const math = require('%s');
const cfg = %s;
const data = %s;
function getN(obj, path){ return path.split('.').reduce((a,k)=> (a===undefined||a===null)?undefined:a[k], obj); }
function setN(obj, path, v){ const ks=path.split('.'); let c=obj; for(let i=0;i<ks.length-1;i++){ if(c[ks[i]]===undefined||c[ks[i]]===null) c[ks[i]]={}; c=c[ks[i]]; } c[ks[ks.length-1]]=v; }
let out = {};
for (const target of Object.keys(cfg)) {
  let f = cfg[target].substring(1).trim();
  const deps = f.match(/[A-Za-z_][A-Za-z0-9_]*(?:\\.[A-Za-z_][A-Za-z0-9_]*)+/g) || [];
  deps.sort((a,b)=>b.length-a.length);
  const scope = {};
  for (const dep of [...new Set(deps)]) {
    const safe = dep.replace(/\\./g,'_');
    f = f.split(dep).join(safe);
    let v = getN(data, dep);
    if (typeof v !== 'object' || v === null) { const n = Number(v); v = Number.isFinite(n) ? n : 0; }
    scope[safe] = v;
  }
  let r = math.evaluate(f, scope);
  if (typeof r === 'number' && isFinite(r)) r = Math.round(r*10000)/10000;
  setN(data, target, r);
  out[target] = r;
}
console.log(JSON.stringify(out, null, 1));
""" % (
    os.path.abspath("frontend/node_modules/mathjs").replace("\\", "/"),
    json.dumps(cono_calc),
    json.dumps(scope_data),
)

open(os.path.join(BASE, "_prueba_cono.js"), "w", encoding="utf-8").write(js)
r = subprocess.run(["node", os.path.join(BASE, "_prueba_cono.js")], capture_output=True, text=True, cwd=BASE)
print(r.stdout)
if r.returncode != 0:
    print("ERROR:", r.stderr[-800:])
