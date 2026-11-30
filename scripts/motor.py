# -*- coding: utf-8 -*-
"""
Motor de referencia (Python) del artefacto «Obligaciones agregadas».

Implementa exactamente las mismas bases técnicas que la página web (index.html)
para poder auditar sus resultados. Ver el dosier técnico, capítulos 3 a 9.

Uso:  python motor.py cartera.csv [fecha_valoracion AAAA-MM-DD] [interes_global]
"""
import csv, json, math, sys, datetime as dt, pathlib
from collections import defaultdict, OrderedDict

AQUI = pathlib.Path(__file__).resolve().parent

# ----------------------------------------------------------------------------
# 1. Tablas de mortalidad
# ----------------------------------------------------------------------------
TABLAS_INFO = OrderedDict([
    ("PER2020_Ind_2o",       ("PER2020 Individuales, 2.º orden", "supervivencia", "2o")),
    ("PER2020_Col_2o",       ("PER2020 Colectivos, 2.º orden", "supervivencia", "2o")),
    ("PASEM2020_General_2o", ("PASEM2020 General, 2.º orden", "riesgo", "2o")),
    ("PASEM2020_Decesos_2o", ("PASEM2020 Decesos, 2.º orden", "riesgo", "2o")),
    ("PER2020_Ind_1er",      ("PER2020 Individuales, 1.er orden", "supervivencia", "1er")),
    ("PER2020_Col_1er",      ("PER2020 Colectivos, 1.er orden", "supervivencia", "1er")),
    ("PASEM2020_Rel_1er",    ("PASEM2020 Vida-riesgo relacionado, 1.er orden", "riesgo", "1er")),
    ("PASEM2020_NoRel_1er",  ("PASEM2020 Vida-riesgo no relacionado, 1.er orden", "riesgo", "1er")),
    ("PASEM2020_Decesos_1er",("PASEM2020 Decesos, 1.er orden", "riesgo", "1er")),
    ("PE80",                 ("PE-80 (tabla histórica)", "histórica", "-")),
])
A_1ER = {"PER2020_Ind_2o": "PER2020_Ind_1er", "PER2020_Col_2o": "PER2020_Col_1er",
         "PASEM2020_General_2o": "PASEM2020_NoRel_1er", "PASEM2020_Decesos_2o": "PASEM2020_Decesos_1er"}
A_2O = {"PER2020_Ind_1er": "PER2020_Ind_2o", "PER2020_Col_1er": "PER2020_Col_2o",
        "PASEM2020_Rel_1er": "PASEM2020_General_2o", "PASEM2020_NoRel_1er": "PASEM2020_General_2o",
        "PASEM2020_Decesos_1er": "PASEM2020_Decesos_2o"}

MODALIDADES = OrderedDict([
    ("TEMPORAL", "Temporal de fallecimiento"),
    ("VIDA_ENTERA", "Vida entera"),
    ("DOTAL", "Capital diferido (dotal puro)"),
    ("MIXTO", "Mixto"),
    ("DIFERIDO_TEMPORAL", "Temporal diferido"),
    ("VIDA_ENTERA_DIFERIDO", "Vida entera diferido"),
    ("RENTA", "Renta actuarial"),
])
RIESGO = {"TEMPORAL", "VIDA_ENTERA", "MIXTO", "DIFERIDO_TEMPORAL", "VIDA_ENTERA_DIFERIDO"}
FRACC_OK = {1, 2, 3, 4, 6, 12}
INF = 10**6


def cargar_tablas():
    d = json.loads((AQUI / "tablas.json").read_text(encoding="utf-8"))
    return d


class Mortalidad:
    def __init__(self, tablas):
        self.t = tablas

    def omega(self, code):
        return 100 if code == "PE80" else 120

    def q(self, code, sexo, edad, anio_nac):
        w = self.omega(code)
        if edad >= w:
            return 1.0
        if edad < 0:
            raise ValueError("edad negativa")
        tb = self.t[code][sexo]
        if code == "PE80":
            return tb["q"][max(edad, 1)]
        qb = tb["q"][edad] / 1000.0
        if "l" in tb:  # PER generacional
            return qb * math.exp(-tb["l"][edad] * (anio_nac + edad - 2012))
        return qb

    def qvec(self, code, sexo, edad0, anio_nac, esc):
        """q de las edades edad0..omega con los ajustes del escenario."""
        w = self.omega(code)
        out = []
        for k, x in enumerate(range(edad0, w + 1)):
            q = self.q(code, sexo, x, anio_nac) * esc.get("qmult", 1.0)
            if k == 0:
                q += esc.get("qadd1", 0.0)
            out.append(min(1.0, max(0.0, q)))
        if out:
            out[-1] = 1.0
        else:
            out.append(1.0)   # edad por encima de ω (solo al forzar una tabla más corta): fallece en el año
        return out


# ----------------------------------------------------------------------------
# 2. Lectura y validación
# ----------------------------------------------------------------------------
def parse_fecha(s):
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    try:  # número de serie de Excel
        n = float(s.replace(",", "."))
        if 1000 < n < 80000:
            return dt.date(1899, 12, 30) + dt.timedelta(days=int(n))
    except ValueError:
        pass
    return None


def parse_num(s):
    s = (s if s is not None else "")
    s = str(s).strip().replace("€", "").replace("%", "").replace(" ", "")
    if s == "":
        return None
    if "," in s and "." in s:          # 1.234,56
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return "ERR"


def anios(d1, d2):
    return (d2 - d1).days / 365.25


def redondeo(v):
    return int(math.floor(v + 0.5))


SEXOS = {"H": "H", "HOMBRE": "H", "V": "H", "VARON": "H", "VARÓN": "H", "M": "M", "MUJER": "M", "F": "M"}


def leer_csv(path):
    raw = pathlib.Path(path).read_text(encoding="utf-8-sig")
    primera = raw.splitlines()[0]
    sep = max([";", ",", "\t"], key=lambda c: primera.count(c))
    filas = list(csv.DictReader(raw.splitlines(), delimiter=sep))
    return [{(k or "").strip().lower(): (v or "").strip() for k, v in f.items()} for f in filas]


def validar(filas, fval, interes_global, tablas_ok, mort):
    """Devuelve (contratos válidos normalizados, incidencias). Reglas del dosier, cap. 11."""
    inc = []      # (fila, id, codigo, nivel, mensaje)
    validos = []
    vistos = set()
    personas = {}
    for nfila, f in enumerate(filas, start=2):
        errs, warns = [], []
        cid = f.get("id_contrato", "")
        pid = f.get("id_persona", "")
        if not cid:
            errs.append(("E01", "id_contrato vacío"))
        elif cid in vistos:
            errs.append(("E01", "id_contrato duplicado"))
        vistos.add(cid)
        if not pid:
            errs.append(("E02", "id_persona vacío"))
        sexo = SEXOS.get(f.get("sexo", "").upper())
        if not sexo:
            errs.append(("E03", "sexo no reconocido"))
        fn = parse_fecha(f.get("fecha_nacimiento"))
        fe = parse_fecha(f.get("fecha_emision"))
        if not fn or fn > fval:
            errs.append(("E04", "fecha_nacimiento inválida o posterior a la valoración"))
        if not fe or fe > fval:
            errs.append(("E05", "fecha_emision inválida o posterior a la valoración"))
        if fn and fe and fe < fn:
            errs.append(("E04", "fecha_emision anterior a la fecha_nacimiento"))
        mod = f.get("modalidad", "").upper().replace(" ", "_")
        if mod not in MODALIDADES:
            errs.append(("E06", "modalidad no reconocida"))
        C = parse_num(f.get("capital"))
        if C in (None, "ERR") or C <= 0:
            errs.append(("E07", "capital ausente, no numérico o ≤ 0"))
        Csup = parse_num(f.get("capital_supervivencia"))
        n = parse_num(f.get("duracion"))
        m = parse_num(f.get("diferimiento"))
        mr = parse_num(f.get("fraccionamiento_renta"))
        tr = (f.get("tipo_renta") or "PRE").upper()
        rev = parse_num(f.get("revalorizacion"))
        tp = (f.get("tipo_prima") or "").upper()
        P = parse_num(f.get("prima"))
        npag = parse_num(f.get("duracion_pagos"))
        mp = parse_num(f.get("fraccionamiento_prima"))
        G = parse_num(f.get("gastos_gestion"))
        it = parse_num(f.get("interes_tecnico"))
        tabla = f.get("tabla", "")
        estado = (f.get("estado") or "VIGENTE").upper()

        def entero_pos(v, cod, nombre, oblig, minimo=1):
            if v is None:
                if oblig:
                    errs.append((cod, f"{nombre} obligatorio para {mod}"))
                return None
            if v == "ERR" or v != int(v) or v < minimo:
                errs.append((cod, f"{nombre} debe ser un entero ≥ {minimo}"))
                return None
            return int(v)

        if mod in ("TEMPORAL", "DOTAL", "MIXTO", "DIFERIDO_TEMPORAL"):
            n = entero_pos(n, "E08", "duracion", True)
        elif mod == "RENTA":
            n = entero_pos(n, "E08", "duracion", False)
        else:
            if n not in (None,):
                warns.append(("W04", "duracion se ignora en esta modalidad"))
            n = None
        if mod in ("DIFERIDO_TEMPORAL", "VIDA_ENTERA_DIFERIDO"):
            m = entero_pos(m, "E09", "diferimiento", True, 1)
        elif mod == "RENTA":
            m = entero_pos(m, "E09", "diferimiento", False, 0) or 0
        else:
            if m not in (None, 0.0):
                warns.append(("W04", "diferimiento se ignora en esta modalidad"))
            m = 0
        if mod == "RENTA":
            if mr is None:
                mr = 1
            elif mr == "ERR" or mr not in FRACC_OK:
                errs.append(("E10", "fraccionamiento_renta no admitido (1, 2, 3, 4, 6 o 12)"))
            if tr not in ("PRE", "POS"):
                errs.append(("E10", "tipo_renta debe ser PRE o POS"))
            if rev is None:
                rev = 0.0
            elif rev == "ERR" or rev < -10 or rev > 20:
                errs.append(("E12", "revalorizacion fuera de rango (−10 % a 20 %)"))
        else:
            if mr not in (None, 1.0):
                warns.append(("W04", "fraccionamiento_renta se ignora en esta modalidad"))
            mr, rev = 1, 0.0
        if mod == "MIXTO":
            if Csup is None:
                Csup = C
            elif Csup == "ERR" or Csup < 0:
                errs.append(("E07", "capital_supervivencia no válido"))
        else:
            Csup = None
        if tp == "":
            tp = "UNICA" if (mod == "RENTA" and not m) else "PERIODICA"
        if tp not in ("UNICA", "PERIODICA"):
            errs.append(("E15", "tipo_prima debe ser UNICA o PERIODICA"))
        if P == "ERR" or (P is not None and P < 0):
            errs.append(("E15", "prima no numérica o negativa"))
        if mp is None:
            mp = 1
        elif mp == "ERR" or mp not in FRACC_OK:
            errs.append(("E10", "fraccionamiento_prima no admitido"))
        if G is None:
            G = 0.0
        elif G == "ERR" or G < 0:
            errs.append(("E15", "gastos_gestion no numérico o negativo"))
        if it is None:
            it = interes_global
        elif it == "ERR" or it < -2 or it > 15:
            errs.append(("E12", "interes_tecnico fuera de rango (−2 % a 15 %)"))
        else:
            it = it
        tabla_c = None
        if tabla:
            for code in tablas_ok:
                if code.upper() == tabla.upper():
                    tabla_c = code
            if not tabla_c:
                errs.append(("E11", "tabla no reconocida"))
        if estado not in ("VIGENTE", "FALLECIDO", "RESCATADO", "VENCIDO", "ANULADO", "REDUCIDO"):
            errs.append(("E16", "estado no reconocido"))

        # Duración total D y periodo de pago
        D = None
        if not errs:
            D = {"TEMPORAL": n, "DOTAL": n, "MIXTO": n, "DIFERIDO_TEMPORAL": (m or 0) + (n or 0),
                 "VIDA_ENTERA": INF, "VIDA_ENTERA_DIFERIDO": INF,
                 "RENTA": (m + n) if n else INF}[mod]
            if tp == "PERIODICA":
                if mod == "RENTA" and m == 0:
                    errs.append(("E16", "renta inmediata con prima periódica"))
                defecto = {"VIDA_ENTERA_DIFERIDO": m, "RENTA": m}.get(mod, D)
                if npag is None:
                    npag = defecto
                elif npag == "ERR" or npag != int(npag) or npag < 1:
                    errs.append(("E08", "duracion_pagos debe ser un entero ≥ 1"))
                else:
                    npag = int(npag)
                    lim = m if mod == "RENTA" else D
                    if npag > lim:
                        warns.append(("W05", f"duracion_pagos > {lim}: se trunca"))
                        npag = lim
            else:
                npag = 0
                if P not in (None, 0.0):
                    pass

        # Persona
        if not errs:
            if pid in personas:
                s0, fn0 = personas[pid]
                if s0 != sexo or fn0 != fn:
                    errs.append(("E14", "misma persona con distinto sexo o fecha de nacimiento"))
            else:
                personas[pid] = (sexo, fn)
        if errs:
            for c_, msg in errs:
                inc.append((nfila, cid, c_, "error", msg))
            continue

        # Edades y antigüedad
        xv = redondeo(anios(fn, fval))
        y = redondeo(anios(fe, fval))
        x = xv - y
        if tabla_c is None:
            tabla_c = "PASEM2020_General_2o" if mod in RIESGO else "PER2020_Ind_2o"
            tabla_def = True
        else:
            tabla_def = False
            fam = TABLAS_INFO[tabla_c][1]
            if (mod in RIESGO and fam == "supervivencia") or (mod not in RIESGO and fam == "riesgo"):
                warns.append(("W03", "tabla poco coherente con la modalidad"))
        w = mort.omega(tabla_c)
        if xv > w or x < 0:
            inc.append((nfila, cid, "E13", "error", f"edad a la valoración ({xv}) fuera de la tabla"))
            continue
        if estado != "VIGENTE":
            inc.append((nfila, cid, "N01", "no vigente", f"estado {estado}: no se valora"))
            continue
        if y >= D:
            inc.append((nfila, cid, "N02", "no vigente", "contrato vencido a la fecha de valoración"))
            continue
        if D != INF and x + D > w + 1:
            warns.append(("W02", "la cobertura supera la edad final de la tabla"))
        if C > 5_000_000:
            warns.append(("W06", "capital superior a 5 M€ (concentración)"))
        if x > 85 or (mod in RIESGO and x < 14):
            warns.append(("W07", f"edad de emisión atípica ({x})"))
        c = dict(id=cid, pid=pid, sexo=sexo, anio_nac=fn.year, fn=fn, fe=fe, mod=mod, C=C,
                 Csup=Csup, n=n, m=m, mr=int(mr), tr=tr, rev=(rev or 0) / 100.0, tp=tp,
                 P=P, npag=npag, mp=int(mp), G=G, i=it / 100.0, tabla=tabla_c, tabla_def=tabla_def,
                 D=D, xv=xv, y=y, x=x, fila=nfila)
        if tp == "PERIODICA" and P is not None:
            pe = prima_equivalencia(c, mort, tabla_c, c["i"])
            if P < 0.95 * pe:
                warns.append(("W08", f"prima declarada ({P:,.2f}) inferior al 95 % de la de equivalencia ({pe:,.2f})"))
        c["n_warn"] = len(warns)
        for c_, msg in warns:
            inc.append((nfila, cid, c_, "advertencia", msg))
        validos.append(c)
    return validos, inc


# ----------------------------------------------------------------------------
# 3. Sucesos del contrato en tiempo de póliza (en doceavos de año)
# ----------------------------------------------------------------------------
def sucesos(c, P_anual, desde_y, horizonte):
    """Lista de pagos ligados a la supervivencia (t12, importe, tipo) con t ≥ desde_y,
    y cobertura de fallecimiento [a, b) en años de póliza.
    tipo: 'S' capital de supervivencia, 'R' renta, 'P' prima (importe negativo), 'G' gasto."""
    y12 = desde_y * 12
    fin = desde_y + horizonte          # primer año de póliza fuera del horizonte
    out = []
    mod = c["mod"]
    a = b = 0
    if mod in ("TEMPORAL", "MIXTO"):
        a, b = 0, c["n"]
    elif mod == "VIDA_ENTERA":
        a, b = 0, INF
    elif mod == "DIFERIDO_TEMPORAL":
        a, b = c["m"], c["m"] + c["n"]
    elif mod == "VIDA_ENTERA_DIFERIDO":
        a, b = c["m"], INF
    if mod == "DOTAL":
        out.append((c["n"] * 12, c["C"], "S"))
    if mod == "MIXTO" and c["Csup"]:
        out.append((c["n"] * 12, c["Csup"], "S"))
    if mod == "RENTA":
        mr, d = c["mr"], c["m"]
        paso = 12 // mr
        ultimo = (d + c["n"]) if c["n"] else fin
        h = 0
        while True:
            t12 = d * 12 + h * paso + (paso if c["tr"] == "POS" else 0)
            if t12 > ultimo * 12 or (c["tr"] == "PRE" and t12 >= ultimo * 12) or t12 >= fin * 12:
                break
            out.append((t12, c["C"] / mr * (1 + c["rev"]) ** (h // mr), "R"))
            h += 1
    if c["tp"] == "PERIODICA" and P_anual:
        paso = 12 // c["mp"]
        lim = min(c["npag"], fin) * 12
        t12 = 0
        while t12 < lim:
            out.append((t12, -P_anual / c["mp"], "P"))
            t12 += paso
    if c["G"]:
        lim = min(c["D"], fin)
        for t in range(0, lim):
            out.append((t * 12, c["G"], "G"))
    out = [(t - y12, v, k) for (t, v, k) in out if t >= y12]
    return out, (a, b)


def rejilla_necesaria(c):
    if c["mod"] == "RENTA" and c["mr"] > 1:
        return 12
    if c["tp"] == "PERIODICA" and c["mp"] > 1:
        return 12
    return 1


class Ley:
    """Ley de mortalidad de una cabeza a partir de la valoración en una rejilla de g pasos por año (UDD)."""
    def __init__(self, qv, g):
        self.g = g
        self.qv = qv
        J = len(qv) * g
        self.P = [0.0] * J
        kp = 1.0
        self.kp = []
        for k, q in enumerate(qv):
            self.kp.append(kp)
            for r in range(g):
                self.P[k * g + r] = kp * q / g
            kp *= (1 - q)
        self.kp.append(kp)
        F, s = [], 0.0
        for p in self.P:
            s += p
            F.append(s)
        F[-1] = 1.0
        self.F = F

    def vivo(self, s):
        """P(J ≥ s) = probabilidad de estar vivo en el instante s/g (UDD)."""
        k, r = divmod(s, self.g)
        if k >= len(self.qv):
            return 0.0
        return self.kp[k] * (1 - r / self.g * self.qv[k])


def vectores(c, P_anual, desde_y, edad, qv, g, i, ginf=0.0):
    """Vectores del contrato en la rejilla: L(j), B(j) y esperanzas por componente.
    ginf: inflación anual de los gastos desde la fecha de valoración (escenario de gastos)."""
    nanos = len(qv)
    sus, (a, b) = sucesos(c, P_anual, desde_y, nanos)
    if ginf:
        sus = [(t, v * (1 + ginf) ** (t / 12) if k == "G" else v, k) for (t, v, k) in sus]
    v = 1.0 / (1.0 + i)
    J = nanos * g
    paso = 12 // g
    SA_L = [0.0] * (J + 1)
    SA_B = [0.0] * (J + 1)
    for t12, imp, tipo in sus:
        assert t12 % paso == 0, "rejilla insuficiente"
        s = t12 // paso
        if s >= J:
            continue
        pv = imp * v ** (t12 / 12)
        SA_L[s] += pv
        if tipo in ("S", "R"):
            SA_B[s] += pv
    DB = [0.0] * nanos
    for k in range(nanos):
        t = desde_y + k
        if a <= t < b:
            DB[k] = c["C"] * v ** (k + 1)
    L, B = [0.0] * J, [0.0] * J
    acL = acB = 0.0
    for j in range(J):
        acL += SA_L[j]
        acB += SA_B[j]
        L[j] = acL + DB[j // g]
        B[j] = acB + DB[j // g]
    return L, B, sus, (a, b), DB


def esperanzas(c, sus, ab, DB, ley, desde_y, i):
    """E[B], E[G], E[I] y flujos esperados (sin descontar) por instante (en doceavos)."""
    g = ley.g
    paso = 12 // g
    EB = EG = EI = 0.0
    v = 1 / (1 + i)
    flujos = []   # (t12_desde_valoración, importe esperado, tipo)
    for t12, imp, tipo in sus:
        s = t12 // paso
        pv = ley.vivo(s)
        if pv == 0:
            continue
        e = imp * pv
        flujos.append((t12, e, tipo))
        d = e * v ** (t12 / 12)
        if tipo in ("S", "R"):
            EB += d
        elif tipo == "G":
            EG += d
        else:
            EI += -d
    for k, db in enumerate(DB):
        if db:
            pk = ley.kp[k] * ley.qv[k]
            EB += db * pk
            flujos.append(((k + 1) * 12, c["C"] * pk, "F"))
    return EB, EG, EI, flujos


def momentos(P, X):
    E1 = sum(p * x for p, x in zip(P, X))
    E2 = sum(p * x * x for p, x in zip(P, X))
    E3 = sum(p * x ** 3 for p, x in zip(P, X))
    E4 = sum(p * x ** 4 for p, x in zip(P, X))
    var = max(0.0, E2 - E1 ** 2)
    m3 = E3 - 3 * E1 * E2 + 2 * E1 ** 3
    m4 = E4 - 4 * E1 * E3 + 6 * E1 ** 2 * E2 - 3 * E1 ** 4
    return dict(E=E1, E2=E2, var=var, sd=math.sqrt(var), m3=m3, m4=m4,
                g1=(m3 / var ** 1.5 if var > 0 else 0.0), g2=(m4 / var ** 2 if var > 0 else 0.0))


# ----------------------------------------------------------------------------
# 4. Valoración de la cartera
# ----------------------------------------------------------------------------
def tabla_efectiva(c, base):
    if base == "contrato":
        return c["tabla"]
    if base == "1er":
        return A_1ER.get(c["tabla"], c["tabla"])
    if base == "2o":
        return A_2O.get(c["tabla"], c["tabla"])
    return base


def prima_equivalencia(c, mort, tabla, i):
    """Prima anual de inventario por equivalencia en la emisión: E[0B] + E[0G] = P · E[0I(1)]."""
    qv = mort.qvec(tabla, c["sexo"], c["x"], c["anio_nac"], {})
    g = rejilla_necesaria(c)
    ley = Ley(qv, g)
    c1 = dict(c, tp="PERIODICA")
    L, B, sus, ab, DB = vectores(c1, 1.0, 0, c["x"], qv, g, i)
    EB, EG, EI, _ = esperanzas(c1, sus, ab, DB, ley, 0, i)
    return (EB + EG) / EI if EI > 0 else 0.0


def valorar(contratos, mort, base="contrato", esc=None, i_desplaz=0.0, gmult=1.0, primas=None,
            detalle=True):
    """Valora la cartera. Devuelve totales, resultados por contrato y por modalidad.
    primas: dict id -> prima anual ya fijada (para los escenarios); si None se calcula."""
    esc = esc or {}
    if primas is None:
        primas = {}
        for c in contratos:
            if c["tp"] == "PERIODICA":
                if c["P"] is None:
                    primas[c["id"]] = prima_equivalencia(c, mort, tabla_efectiva(c, base), c["i"])
                else:
                    primas[c["id"]] = c["P"]
            else:
                primas[c["id"]] = 0.0
    por_persona = defaultdict(list)
    for c in contratos:
        por_persona[c["pid"]].append(c)
    res_c = {}
    tot = defaultdict(float)
    mods = defaultdict(lambda: defaultdict(float))
    flujos_tot = defaultdict(lambda: defaultdict(float))   # (i) -> (t12,tipo) -> importe
    for pid, cs in por_persona.items():
        g = max(rejilla_necesaria(c) for c in cs)
        leyes = {}
        vec = []
        for c in cs:
            tb = tabla_efectiva(c, base)
            i = c["i"] + i_desplaz
            cc = dict(c, G=c["G"] * gmult)
            if tb not in leyes:
                qv = mort.qvec(tb, c["sexo"], c["xv"], c["anio_nac"], esc)
                leyes[tb] = Ley(qv, g)
            ley = leyes[tb]
            L, B, sus, ab, DB = vectores(cc, primas[c["id"]], c["y"], c["xv"], ley.qv, g, i, esc.get("ginf", 0.0))
            EB, EG, EI, fl = esperanzas(cc, sus, ab, DB, ley, c["y"], i)
            mL = momentos(ley.P, L)
            mB = momentos(ley.P, B)
            res_c[c["id"]] = dict(EB=EB, EG=EG, EI=EI, EL=mL["E"], sdL=mL["sd"], varL=mL["var"],
                                  g1L=mL["g1"], g2L=mL["g2"], EBm=mB["E"], sdB=mB["sd"], prima=primas[c["id"]],
                                  tabla=tb)
            for t12, e, tipo in fl:
                flujos_tot[round(i, 8)][(t12, tipo)] += e
            vec.append((c, tb, L, B))
        # Distribución conjunta de la persona: misma U para todas las tablas (acoplamiento comonótono)
        tbs = list(leyes.keys())
        puntos = sorted(set(f for tb in tbs for f in leyes[tb].F))
        idx = {tb: 0 for tb in tbs}
        u0 = 0.0
        acc = defaultdict(float)
        cov = defaultdict(float)
        covB = defaultdict(float)
        modsum = defaultdict(lambda: [0.0, 0.0])  # E, E2 por modalidad (stand-alone dentro de la persona)
        pares = []
        for u1 in puntos:
            p = u1 - u0
            if p <= 0:
                continue
            for tb in tbs:
                F = leyes[tb].F
                while F[idx[tb]] < u1 - 1e-15 and idx[tb] < len(F) - 1:
                    idx[tb] += 1
            S = SB = 0.0
            pm = defaultdict(float)
            vals = []
            for c, tb, L, B in vec:
                j = idx[tb]
                S += L[j]
                SB += B[j]
                pm[c["mod"]] += L[j]
                vals.append((c["id"], L[j], B[j]))
            pares.append((p, S))
            acc["E"] += p * S; acc["E2"] += p * S * S; acc["E3"] += p * S ** 3; acc["E4"] += p * S ** 4
            acc["EB"] += p * SB; acc["EB2"] += p * SB * SB; acc["EB3"] += p * SB ** 3; acc["EB4"] += p * SB ** 4
            for cid, l, bb in vals:
                cov[cid] += p * l * S
                covB[cid] += p * bb * SB
            for mo, s in pm.items():
                modsum[mo][0] += p * s
                modsum[mo][1] += p * s * s
            u0 = u1
        E, E2, E3, E4 = acc["E"], acc["E2"], acc["E3"], acc["E4"]
        var = E2 - E * E
        k3 = E3 - 3 * E * E2 + 2 * E ** 3
        k4 = (E4 - 4 * E * E3 + 6 * E * E * E2 - 3 * E ** 4) - 3 * var * var
        EBp = acc["EB"]
        varB = acc["EB2"] - EBp ** 2
        k3B = acc["EB3"] - 3 * EBp * acc["EB2"] + 2 * EBp ** 3
        k4B = (acc["EB4"] - 4 * EBp * acc["EB3"] + 6 * EBp ** 2 * acc["EB2"] - 3 * EBp ** 4) - 3 * varB ** 2
        tot["rho3"] += sum(p * abs(S - E) ** 3 for p, S in pares)   # para la cota de Berry–Esseen
        tot["E"] += E; tot["var"] += var; tot["k3"] += k3; tot["k4"] += k4
        tot["EBv"] += EBp; tot["varB"] += varB; tot["k3B"] += k3B; tot["k4B"] += k4B
        tot["sum_var2"] += var * var
        tot["max_var"] = max(tot["max_var"], var)
        tot["personas"] += 1
        for c, tb, L, B in vec:
            r = res_c[c["id"]]
            r["cov"] = cov[c["id"]] - r["EL"] * E
            r["covB"] = covB[c["id"]] - r["EBm"] * EBp
            for k in ("EB", "EG", "EI", "EL"):
                tot[k] += r[k]
                mods[c["mod"]][k] += r[k]
            mods[c["mod"]]["cov"] += r["cov"]
            mods[c["mod"]]["n"] += 1
            mods[c["mod"]]["C"] += c["C"]
        for mo, (e1, e2) in modsum.items():
            mods[mo]["var_sa"] += e2 - e1 * e1
            mods[mo]["personas"] += 1
    tot["sd"] = math.sqrt(tot["var"])
    tot["g1"] = tot["k3"] / tot["var"] ** 1.5 if tot["var"] > 0 else 0
    tot["g2exc"] = tot["k4"] / tot["var"] ** 2 if tot["var"] > 0 else 0
    tot["sdB"] = math.sqrt(tot["varB"])
    tot["g1B"] = tot["k3B"] / tot["varB"] ** 1.5 if tot["varB"] > 0 else 0
    tot["Neff"] = tot["var"] ** 2 / tot["sum_var2"] if tot["sum_var2"] else 0
    tot["berry_esseen"] = 0.56 * tot["rho3"] / tot["var"] ** 1.5 if tot["var"] > 0 else 0
    tot["max_cuota_var"] = tot["max_var"] / tot["var"] if tot["var"] > 0 else 0
    tot["contratos"] = len(contratos)
    return dict(tot=dict(tot), contratos=res_c, mods={k: dict(v) for k, v in mods.items()},
                flujos={k: dict(v) for k, v in flujos_tot.items()}, primas=primas)


# ----------------------------------------------------------------------------
# 5. Flujos esperados, run-off y medidas de riesgo
# ----------------------------------------------------------------------------
def flujos_anuales(res, anios=10):
    """Flujos esperados sin descontar por año: pagos ligados a la supervivencia en [t-1, t)
    y capitales de fallecimiento pagados en t."""
    out = [defaultdict(float) for _ in range(anios)]
    for i, fl in res["flujos"].items():
        for (t12, tipo), e in fl.items():
            if tipo == "F":
                t = t12 // 12 - 1
            else:
                t = t12 // 12
            if 0 <= t < anios:
                out[t][tipo] += e
    return out


def runoff(res, anios=10):
    """Provisión esperada a cierre de cada año t (cartera cerrada)."""
    out = []
    for t in range(anios + 1):
        R = 0.0
        for i, fl in res["flujos"].items():
            v = 1 / (1 + i)
            for (t12, tipo), e in fl.items():
                tau = t12 / 12
                if (tipo == "F" and tau > t) or (tipo != "F" and tau >= t):
                    sg = 1 if tipo in ("F", "S", "R", "G") else -1
                    R += sg * abs(e) * v ** (tau - t)
        out.append(R)
    return out


def norm_ppf(p):
    # Acklam
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    cc = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    pl = 0.02425
    if p < pl:
        q = math.sqrt(-2 * math.log(p))
        return (((((cc[0]*q+cc[1])*q+cc[2])*q+cc[3])*q+cc[4])*q+cc[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > 1 - pl:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((cc[0]*q+cc[1])*q+cc[2])*q+cc[3])*q+cc[4])*q+cc[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def riesgo(tot, alfa=0.995):
    z = norm_ppf(alfa)
    E, sd, g1 = tot["E"], tot["sd"], tot["g1"]
    var_n = E + z * sd
    var_np = E + sd * (z + g1 / 6 * (z * z - 1))
    tvar_n = E + sd * math.exp(-z * z / 2) / math.sqrt(2 * math.pi) / (1 - alfa)
    return dict(z=z, VaR_normal=var_n, SCR_normal=var_n - E, VaR_NP=var_np, SCR_NP=var_np - E, TVaR_normal=tvar_n)


# ----------------------------------------------------------------------------
if __name__ == "__main__":
    ruta = sys.argv[1]
    fval = parse_fecha(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2026, 12, 31)
    ig = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
    mort = Mortalidad(cargar_tablas())
    filas = leer_csv(ruta)
    cs, inc = validar(filas, fval, ig, list(TABLAS_INFO), mort)
    print(f"filas {len(filas)} · válidos {len(cs)} · incidencias {len(inc)}")
    r = valorar(cs, mort)
    t = r["tot"]
    print(f"E[L] = {t['E']:,.2f}  SD = {t['sd']:,.2f}  g1 = {t['g1']:.4f}  E[B]={t['EB']:,.2f} E[I]={t['EI']:,.2f} E[G]={t['EG']:,.2f}")
    print(riesgo(t))
