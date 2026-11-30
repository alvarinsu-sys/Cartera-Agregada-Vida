# -*- coding: utf-8 -*-
"""Contraste del motor con los ejercicios resueltos (dosier, cap. 15).
Hipótesis de esos ejercicios: valoración en 2026, nacido en 2026 − x, i = 3 %, emisión hoy (y = 0),
fallecimiento y mixtos con PASEM2020 General 2.º orden, supervivencia y rentas con PER2020 Ind. 2.º orden."""
import json, sys
from motor import Mortalidad, cargar_tablas, valorar, INF

mort = Mortalidad(cargar_tablas())


def ct(id_, pid, sexo, x, mod, C, n=None, m=0, mr=1, tr="PRE", Csup=None):
    D = {"TEMPORAL": n, "DOTAL": n, "MIXTO": n, "DIFERIDO_TEMPORAL": (m or 0) + (n or 0), "VIDA_ENTERA": INF,
         "VIDA_ENTERA_DIFERIDO": INF, "RENTA": (m + n) if n else INF}[mod]
    tabla = "PER2020_Ind_2o" if mod in ("DOTAL", "RENTA") else "PASEM2020_General_2o"
    return dict(id=id_, pid=pid, sexo=sexo, anio_nac=2026 - x, mod=mod, C=C, Csup=(Csup or C) if mod == "MIXTO" else None,
                n=n, m=m, mr=mr, tr=tr, rev=0.0, tp="UNICA", P=None, npag=0, mp=1, G=0.0, i=0.03, tabla=tabla,
                D=D, xv=x, y=0, x=x)


CASOS = [  # (nombre, contratos, E_H, sd_H, E_M, sd_M)
    ("Ej. 1 · 1.000.000 A¹23:42", [("TEMPORAL", 1e6, 42, 0)], 23, 28167.07, 106315.39, 13906.32, 75973.70),
    ("Ej. 2 · 2.000.000 37|A¹23:10", [("DIFERIDO_TEMPORAL", 2e6, 10, 37)], 23, 37314.52, 140381.77, 17389.82, 97536.91),
    ("Ej. 3 · A¹23:42 (1 M) + 42|A23 (500.000)", [("TEMPORAL", 1e6, 42, 0), ("VIDA_ENTERA_DIFERIDO", 5e5, None, 42)], 23,
     97873.60, 90460.59, 79591.05, 66559.97),
    ("Dotal · 200.000 16E7", [("DOTAL", 2e5, 16, 0)], 7, 124522.83, 3710.47, 124557.32, 3078.13),
    ("Caso 3 · 500.000 A45:17", [("MIXTO", 5e5, 17, 0)], 45, 305320.80, 16595.08, 303984.84, 12288.67),
    ("Caso 4 · 300.000 12|A45", [("VIDA_ENTERA_DIFERIDO", 3e5, None, 12)], 45, 87983.58, 33611.24, 79143.19, 26747.00),
    ("Caso 5 · A¹30:35 (600.000) + 35|A30 (200.000)", [("TEMPORAL", 6e5, 35, 0), ("VIDA_ENTERA_DIFERIDO", 2e5, None, 35)], 30,
     53980.00, 65340.47, 42150.51, 48342.11),
    ("Renta · 12.000 48|a(12)22 pos", [("RENTA", 12000, None, 48, 12, "POS")], 22, 46959.61, 16047.97, 52537.09, 13355.77),
    ("Renta 1 · 12.000 20|ä(12)45", [("RENTA", 12000, None, 20, 12, "PRE")], 45, 114811.92, 39480.69, 128331.10, 32888.05),
    ("Renta 2 · 8.000 18|a(2)50", [("RENTA", 8000, None, 18, 2, "POS")], 50, 72346.69, 28222.83, 82585.06, 23874.21),
    ("Renta 4 · 60.000 28|a(6)39", [("RENTA", 60000, None, 28, 6, "POS")], 39, 434936.28, 154259.22, 488191.94, 129099.11),
    ("Renta 5 · 6.000 3|ä(12)25:4", [("RENTA", 6000, 4, 3, 12, "PRE")], 25, 20722.85, 558.14, 20731.65, 390.06),
]

filas = []
peor = 0.0
for nombre, specs, x, EH, sH, EM, sM in CASOS:
    for sexo, Eref, sref in (("H", EH, sH), ("M", EM, sM)):
        cs = []
        for k, s in enumerate(specs):
            mod, C, n, m = s[:4]
            mr = s[4] if len(s) > 4 else 1
            tr = s[5] if len(s) > 5 else "PRE"
            cs.append(ct(f"{nombre}-{k}", "P1", sexo, x, mod, C, n, m, mr, tr))
        r = valorar(cs, mort)["tot"]
        dE, ds = r["E"] - Eref, r["sd"] - sref
        peor = max(peor, abs(dE), abs(ds))
        filas.append(dict(caso=nombre, sexo=sexo, E=r["E"], E_ref=Eref, sd=r["sd"], sd_ref=sref))
        print(f"{nombre:48s} {sexo}  E={r['E']:>14,.2f} (ref {Eref:>14,.2f}, Δ {dE:+.3f})   SD={r['sd']:>14,.2f} (ref {sref:>14,.2f}, Δ {ds:+.3f})")
print("Máxima diferencia absoluta:", round(peor, 4))
json.dump(filas, open(sys.argv[1] if len(sys.argv) > 1 else "test_ejercicios.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
