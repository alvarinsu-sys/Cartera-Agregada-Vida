# -*- coding: utf-8 -*-
"""Resultados de referencia de cada cartera (para el anexo de verificación del dosier y para auditar la web).
Bases centrales: valoración 31/12/2026, interés global 3 %, tabla según contrato."""
import json, sys, time, math, pathlib, datetime as dt
from collections import Counter
from motor import (Mortalidad, cargar_tablas, leer_csv, validar, valorar, riesgo, flujos_anuales, runoff,
                   TABLAS_INFO)

AQUI = pathlib.Path(__file__).resolve().parent
DATOS = AQUI.parent / "datos"
FVAL = dt.date(2026, 12, 31)
mort = Mortalidad(cargar_tablas())

ESCENARIOS = [   # misma lista que la web (dosier, cap. 11)
    ("Central", {}),
    ("Interés −100 pb", dict(di=-0.01)),
    ("Interés −50 pb", dict(di=-0.005)),
    ("Interés +50 pb", dict(di=+0.005)),
    ("Interés +100 pb", dict(di=+0.01)),
    ("Mortalidad +10 %", dict(esc={"qmult": 1.10})),
    ("Mortalidad −10 %", dict(esc={"qmult": 0.90})),
    ("SII · Mortalidad +15 %", dict(esc={"qmult": 1.15})),
    ("SII · Longevidad −20 %", dict(esc={"qmult": 0.80})),
    ("SII · Gastos +10 % e inflación +1 pp", dict(gm=1.10, esc={"ginf": 0.01})),
    ("SII · Catastrófico +1,5 ‰ el 1.er año", dict(esc={"qadd1": 0.0015})),
    ("Bases de 1.er orden", dict(base="1er")),
    ("Bases de 2.º orden", dict(base="2o")),
]
CORR_VIDA = {("mort", "long"): -0.25, ("mort", "gast"): 0.25, ("mort", "cat"): 0.25,
             ("long", "gast"): 0.25, ("long", "cat"): 0.0, ("gast", "cat"): 0.25}


def scr_vida(d):
    """Agregación de los submódulos con la matriz del art. 136 del Reglamento Delegado (UE) 2015/35."""
    k = list(d)
    s = 0.0
    for a in k:
        for b in k:
            rho = 1.0 if a == b else CORR_VIDA.get((a, b), CORR_VIDA.get((b, a), 0.0))
            s += rho * d[a] * d[b]
    return math.sqrt(s)


def analizar(nombre, solo_validacion=False, escenarios=True):
    t0 = time.time()
    filas = leer_csv(DATOS / nombre)
    cs, inc = validar(filas, FVAL, 3.0, list(TABLAS_INFO), mort)
    cod = Counter(c for _, _, c, _, _ in inc)
    niv = Counter(n for _, _, _, n, _ in inc)
    filas_err = len({f for f, _, _, n, _ in inc if n == "error"})
    filas_nv = len({f for f, _, _, n, _ in inc if n == "no vigente"})
    filas_adv = len({f for f, _, _, n, _ in inc if n == "advertencia"})
    out = dict(fichero=nombre, filas=len(filas), validos=len(cs), personas=len({c["pid"] for c in cs}),
               filas_error=filas_err, filas_no_vigentes=filas_nv, filas_con_advertencia=filas_adv,
               por_codigo=dict(sorted(cod.items())), por_nivel=dict(niv))
    if solo_validacion:
        return out
    r = valorar(cs, mort)
    t = r["tot"]
    out["tot"] = {k: t[k] for k in ("E", "sd", "var", "g1", "g2exc", "EB", "EI", "EG", "EBv", "sdB", "g1B", "Neff", "personas", "berry_esseen", "max_cuota_var")}
    out["riesgo_995"] = riesgo(t, 0.995)
    out["mods"] = r["mods"]
    out["flujos"] = [dict(v) for v in flujos_anuales(r, 10)]
    out["runoff"] = runoff(r, 10)
    out["contratos_muestra"] = {k: r["contratos"][k] for k in list(r["contratos"])[:15]}
    out["primas"] = {k: v for k, v in list(r["primas"].items())[:15]}
    if escenarios:
        esc_out = []
        for en, p in ESCENARIOS:
            if en == "Central":
                rr = r
            else:
                rr = valorar(cs, mort, base=p.get("base", "contrato"), esc=p.get("esc"), i_desplaz=p.get("di", 0.0),
                             gmult=p.get("gm", 1.0), primas=r["primas"])
            dpos = sum(max(0.0, rr["contratos"][k]["EL"] - r["contratos"][k]["EL"]) for k in r["contratos"])
            esc_out.append(dict(escenario=en, E=rr["tot"]["E"], sd=rr["tot"]["sd"], dE=rr["tot"]["E"] - t["E"],
                                suma_deltas_positivos=dpos))
        out["escenarios"] = esc_out
        e = {x["escenario"]: x for x in esc_out}
        sub = {"mort": e["SII · Mortalidad +15 %"]["suma_deltas_positivos"],
               "long": e["SII · Longevidad −20 %"]["suma_deltas_positivos"],
               "gast": max(0.0, e["SII · Gastos +10 % e inflación +1 pp"]["dE"]),
               "cat": max(0.0, e["SII · Catastrófico +1,5 ‰ el 1.er año"]["dE"])}
        out["scr_vida_simplificado"] = dict(sub, total=scr_vida(sub), suma=sum(sub.values()))
    out["segundos_python"] = round(time.time() - t0, 1)
    return out


if __name__ == "__main__":
    nombres = sys.argv[1:] or ["01_cartera_mini_12.csv", "02_cartera_errores.csv", "03_cartera_pequena.csv",
                                "04_cartera_tres_subcarteras.csv", "05_cartera_grande.csv"]
    todo = {}
    for n in nombres:
        o = analizar(n)
        todo[n] = o
        t = o.get("tot", {})
        print(f"\n## {n}: filas {o['filas']}, válidos {o['validos']}, personas {o['personas']}, errores {o['filas_error']}, "
              f"no vigentes {o['filas_no_vigentes']}, con advertencia {o['filas_con_advertencia']}  ({o.get('segundos_python')} s)")
        print("   códigos:", o["por_codigo"])
        if t:
            print(f"   E[L]={t['E']:,.2f}  SD={t['sd']:,.2f}  γ1={t['g1']:.4f}  E[B]={t['EB']:,.2f}  E[I]={t['EI']:,.2f}  E[G]={t['EG']:,.2f}  Neff={t['Neff']:.1f}")
            print(f"   SCR99,5 normal={o['riesgo_995']['SCR_normal']:,.2f}  NP={o['riesgo_995']['SCR_NP']:,.2f}")
            for e in o.get("escenarios", []):
                print(f"   {e['escenario']:28s} E={e['E']:>18,.2f}  ΔE={e['dE']:>+16,.2f}  Σmax(0,Δ)={e['suma_deltas_positivos']:>16,.2f}")
    (AQUI / "resultados_referencia.json").write_text(json.dumps(todo, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
