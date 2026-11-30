# -*- coding: utf-8 -*-
"""Construye index.html a partir de web_plantilla.html inyectando las tablas, el diccionario, las reglas y la cartera mini."""
import json, pathlib
from diccionario import DICCIONARIO, REGLAS
from motor import TABLAS_INFO
from conceptos import CONCEPTOS

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
html = (AQUI / "web_plantilla.html").read_text(encoding="utf-8")
tablas = json.loads((AQUI / "tablas.json").read_text(encoding="utf-8"))
mini = (RAIZ / "datos" / "01_cartera_mini_12.csv").read_text(encoding="utf-8-sig")
rep = {
    "/*__TABLAS__*/null": json.dumps(tablas, separators=(",", ":")),
    "/*__INFO__*/null": json.dumps({k: list(v) for k, v in TABLAS_INFO.items()}, ensure_ascii=False),
    "/*__DICC__*/null": json.dumps(DICCIONARIO, ensure_ascii=False),
    "/*__REGLAS__*/null": json.dumps(REGLAS, ensure_ascii=False),
    "/*__MINI__*/null": json.dumps(mini, ensure_ascii=False),
    "/*__VERIF__*/null": json.dumps(json.loads((AQUI / "verificacion_web.json").read_text(encoding="utf-8")), ensure_ascii=False),
    "/*__CONC__*/null": json.dumps([{k: c[k] for k in ("id", "grupo", "nombre", "apartado", "breve", "media")} for c in CONCEPTOS], ensure_ascii=False),
}
for k, v in rep.items():
    assert k in html, k
    html = html.replace(k, v)
(RAIZ / "index.html").write_text(html, encoding="utf-8")
print("index.html", round(len(html.encode()) / 1024), "KB")
