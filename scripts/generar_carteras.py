# -*- coding: utf-8 -*-
"""Genera las carteras de prueba del artefacto (CSV con «;» y coma decimal, y XLSX).
Datos ficticios: no corresponden a personas reales. Semilla fija para que sean reproducibles."""
import csv, random, math, datetime as dt, pathlib, sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from motor import (Mortalidad, cargar_tablas, validar, prima_equivalencia, TABLAS_INFO, tabla_efectiva)

AQUI = pathlib.Path(__file__).resolve().parent
DATOS = AQUI.parent / "datos"
DATOS.mkdir(exist_ok=True)
FVAL = dt.date(2026, 12, 31)
CAMPOS = ["id_contrato", "id_persona", "sexo", "fecha_nacimiento", "fecha_emision", "modalidad", "capital",
          "capital_supervivencia", "duracion", "diferimiento", "fraccionamiento_renta", "tipo_renta", "revalorizacion",
          "tipo_prima", "prima", "duracion_pagos", "fraccionamiento_prima", "gastos_gestion", "interes_tecnico",
          "tabla", "estado"]
NUM = {"capital", "capital_supervivencia", "revalorizacion", "prima", "gastos_gestion", "interes_tecnico"}
mort = Mortalidad(cargar_tablas())


def fecha_menos(d, anios, rnd=None, dias_extra=0):
    try:
        f = d.replace(year=d.year - anios)
    except ValueError:
        f = d.replace(year=d.year - anios, day=28)
    return f - dt.timedelta(days=dias_extra)


def interes_por_anio(a):
    if a < 2000: return 4.0
    if a < 2009: return 3.0
    if a < 2016: return 2.5
    if a < 2022: return 1.0
    return 2.5


def fila(**kw):
    f = {k: "" for k in CAMPOS}
    f.update({k: v for k, v in kw.items() if v is not None})
    return f


def completar_primas(filas, rnd, p_declarada=0.6, p_insuf=0.0):
    """Para parte de las primas periódicas, declara una prima = prima de equivalencia × (1 + recargo)."""
    cs, _ = validar(filas, FVAL, 3.0, list(TABLAS_INFO), mort)
    por_id = {c["id"]: c for c in cs}
    for f in filas:
        c = por_id.get(f["id_contrato"])
        if not c or c["tp"] != "PERIODICA" or f["prima"] != "":
            continue
        if rnd.random() < p_declarada:
            pe = prima_equivalencia(c, mort, c["tabla"], c["i"])
            recargo = -0.25 if rnd.random() < p_insuf else rnd.uniform(0.03, 0.25)
            f["prima"] = round(pe * (1 + recargo), 2)


def generar(n_personas, semilla, p_no_vigente=0.0, p_insuf=0.0):
    rnd = random.Random(semilla)
    filas = []
    nc = 0
    for p in range(1, n_personas + 1):
        pid = f"P{p:06d}"
        sexo = "H" if rnd.random() < 0.52 else "M"
        perfil = rnd.choices(
            ["temporal", "vida_entera", "mixto", "dotal_nino", "dotal_adulto", "dif_temporal", "ve_diferido",
             "renta_vitalicia", "renta_diferida", "renta_temporal", "combo_riesgo", "combo_ahorro"],
            [30, 6, 12, 4, 3, 3, 4, 14, 9, 5, 6, 4])[0]
        contratos = []
        # Edad de emisión y antigüedad según el perfil
        def emision(xmin, xmax, ymax):
            x = rnd.randint(xmin, xmax)
            y = rnd.randint(0, ymax)
            return x, y
        if perfil == "temporal":
            x, y = emision(22, 58, 20)
            n = rnd.choice([5, 10, 15, 20, 25, 30])
            n = max(n, y + 1)
            n = min(n, max(y + 1, 75 - x))
            contratos.append(dict(modalidad="TEMPORAL", capital=round(math.exp(rnd.gauss(math.log(150000), 0.7)), -3),
                                  duracion=n, tipo_prima="PERIODICA", fraccionamiento_prima=rnd.choice([1, 1, 12]),
                                  gastos_gestion=rnd.choice(["", 25, 40, 60]), _x=x, _y=y))
        elif perfil == "vida_entera":
            x, y = emision(30, 65, 25)
            contratos.append(dict(modalidad="VIDA_ENTERA", capital=round(math.exp(rnd.gauss(math.log(60000), 0.6)), -3),
                                  tipo_prima=rnd.choice(["PERIODICA", "PERIODICA", "UNICA"]),
                                  duracion_pagos=rnd.choice(["", 20, 25]), gastos_gestion=rnd.choice(["", 30]), _x=x, _y=y))
        elif perfil == "mixto":
            x, y = emision(25, 55, 15)
            n = rnd.choice([10, 15, 20, 25]); n = max(n, y + 1)
            C = round(math.exp(rnd.gauss(math.log(60000), 0.6)), -3)
            contratos.append(dict(modalidad="MIXTO", capital=C, capital_supervivencia=rnd.choice(["", "", C / 2]),
                                  duracion=n, tipo_prima="PERIODICA", fraccionamiento_prima=rnd.choice([1, 12]),
                                  gastos_gestion=rnd.choice(["", 30]), _x=x, _y=y))
        elif perfil == "dotal_nino":
            x, y = emision(0, 8, 8)
            n = 18 - x; n = max(n, y + 1)
            contratos.append(dict(modalidad="DOTAL", capital=round(rnd.uniform(6000, 60000), -3), duracion=n,
                                  tipo_prima=rnd.choice(["PERIODICA", "UNICA"]), _x=x, _y=y))
        elif perfil == "dotal_adulto":
            x, y = emision(40, 58, 9)
            n = rnd.choice([10, 15]); n = max(n, y + 1)
            contratos.append(dict(modalidad="DOTAL", capital=round(rnd.uniform(20000, 150000), -3), duracion=n,
                                  tipo_prima=rnd.choice(["PERIODICA", "UNICA"]), _x=x, _y=y))
        elif perfil == "dif_temporal":
            x, y = emision(28, 50, 10)
            m = rnd.choice([5, 10]); n = rnd.choice([10, 15, 20])
            contratos.append(dict(modalidad="DIFERIDO_TEMPORAL", capital=round(math.exp(rnd.gauss(math.log(120000), 0.5)), -3),
                                  diferimiento=m, duracion=n, tipo_prima="PERIODICA", _x=x, _y=min(y, m + n - 1)))
        elif perfil == "ve_diferido":
            x, y = emision(30, 55, 15)
            m = max(5, 65 - x)
            contratos.append(dict(modalidad="VIDA_ENTERA_DIFERIDO", capital=round(rnd.uniform(10000, 100000), -3),
                                  diferimiento=m, tipo_prima=rnd.choice(["PERIODICA", "UNICA"]), _x=x, _y=y))
        elif perfil == "renta_vitalicia":
            x, y = emision(60, 80, 15)
            mr = rnd.choice([12, 12, 12, 1, 4])
            contratos.append(dict(modalidad="RENTA", capital=round(rnd.uniform(4000, 36000), -2), fraccionamiento_renta=mr,
                                  tipo_renta=rnd.choice(["PRE", "PRE", "POS"]), revalorizacion=rnd.choice([0, 0, 1, 2]),
                                  tipo_prima="UNICA", gastos_gestion=rnd.choice(["", 20]),
                                  tabla=rnd.choice(["", "", "", "PER2020_Col_2o"]), _x=x, _y=y))
        elif perfil == "renta_diferida":
            x, y = emision(35, 60, 20)
            d = 65 - x if rnd.random() < 0.6 else 67 - x
            y = min(y, d + 10)
            contratos.append(dict(modalidad="RENTA", capital=round(rnd.uniform(3000, 24000), -2), diferimiento=d,
                                  fraccionamiento_renta=12, tipo_renta="PRE", revalorizacion=rnd.choice([0, 1]),
                                  tipo_prima=rnd.choice(["PERIODICA", "PERIODICA", "UNICA"]), fraccionamiento_prima=rnd.choice([1, 12]),
                                  _x=x, _y=y))
        elif perfil == "renta_temporal":
            x, y = emision(58, 75, 8)
            n = rnd.choice([5, 10, 15, 20]); n = max(n, y + 1)
            contratos.append(dict(modalidad="RENTA", capital=round(rnd.uniform(6000, 30000), -2), duracion=n,
                                  fraccionamiento_renta=rnd.choice([12, 4]), tipo_renta=rnd.choice(["PRE", "POS"]),
                                  tipo_prima="UNICA", _x=x, _y=y))
        elif perfil == "combo_riesgo":   # temporal hasta los 65 + vida entera diferida desde los 65 (como el Ej. 3)
            x, y = emision(25, 50, 15)
            n = 65 - x
            C = round(math.exp(rnd.gauss(math.log(200000), 0.5)), -3)
            contratos.append(dict(modalidad="TEMPORAL", capital=C, duracion=n, tipo_prima="PERIODICA", _x=x, _y=y))
            contratos.append(dict(modalidad="VIDA_ENTERA_DIFERIDO", capital=round(C / 2, -3), diferimiento=n,
                                  tipo_prima="PERIODICA", _x=x, _y=y))
        else:   # combo_ahorro: mixto + renta diferida de jubilación (dos tablas distintas en la misma persona)
            x, y = emision(30, 50, 12)
            n = rnd.choice([15, 20]); n = max(n, y + 1)
            contratos.append(dict(modalidad="MIXTO", capital=round(rnd.uniform(20000, 120000), -3), duracion=n,
                                  tipo_prima="PERIODICA", _x=x, _y=y))
            contratos.append(dict(modalidad="RENTA", capital=round(rnd.uniform(4000, 18000), -2), diferimiento=65 - x,
                                  fraccionamiento_renta=12, tipo_prima="PERIODICA", fraccionamiento_prima=12, _x=x, _y=y))
        # Fechas coherentes: edad de emisión x y antigüedad y medidas a la fecha de valoración
        x0, y0 = contratos[0]["_x"], contratos[0]["_y"]
        dias_nac = rnd.randint(-150, 150)
        fn = fecha_menos(FVAL, x0 + y0, dias_extra=dias_nac)
        for c in contratos:
            nc += 1
            y = c.pop("_y"); c.pop("_x")
            fe = fecha_menos(FVAL, y, dias_extra=rnd.randint(-150, 150))
            if fe > FVAL:
                fe = FVAL
            if fe < fn:
                fe = fn
            ae = fe.year
            it = interes_por_anio(ae) if rnd.random() > 0.1 else ""
            tabla = c.pop("tabla", "")
            if not tabla and ae < 2000 and x0 + y0 <= 85 and rnd.random() < 0.3:
                tabla = "PE80"
            if not tabla and c["modalidad"] in ("TEMPORAL",) and rnd.random() < 0.08:
                tabla = "PASEM2020_NoRel_1er"
            estado = "VIGENTE"
            if rnd.random() < p_no_vigente:
                estado = rnd.choice(["RESCATADO", "ANULADO", "FALLECIDO"])
            filas.append(fila(id_contrato=f"C{nc:07d}", id_persona=pid, sexo=sexo, fecha_nacimiento=fn.isoformat(),
                              fecha_emision=fe.isoformat(), interes_tecnico=it, tabla=tabla, estado=estado,
                              **{k: v for k, v in c.items()}))
    completar_primas(filas, rnd, p_insuf=p_insuf)
    return filas


def fmt_es(v):
    if isinstance(v, float):
        s = f"{v:.2f}".rstrip("0").rstrip(".") if abs(v - round(v)) > 1e-9 else str(int(round(v)))
        return s.replace(".", ",")
    return str(v)


def escribir_csv(filas, nombre):
    ruta = DATOS / nombre
    with open(ruta, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(CAMPOS)
        for f in filas:
            w.writerow([fmt_es(f[k]) if k in NUM and f[k] != "" else f[k] for k in CAMPOS])
    return ruta


DICC = None  # se rellena desde diccionario.py si existe


def escribir_xlsx(filas, nombre):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "cartera"
    ws.append(CAMPOS)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E79")
    for f in filas:
        fila_x = []
        for k in CAMPOS:
            v = f[k]
            if k.startswith("fecha") and v:
                v = dt.date.fromisoformat(v)
            elif v != "" and k not in ("id_contrato", "id_persona", "sexo", "modalidad", "tipo_renta", "tipo_prima", "tabla", "estado"):
                v = float(v)
            fila_x.append(v if v != "" else None)
        ws.append(fila_x)
    for col in ("D", "E"):
        for c in ws[col][1:]:
            c.number_format = "yyyy-mm-dd"
    for i, k in enumerate(CAMPOS, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = max(12, len(k) + 2)
    ws.freeze_panes = "A2"
    try:
        from diccionario import DICCIONARIO
        wd = wb.create_sheet("diccionario")
        wd.append(["Campo", "Exigencia", "Contenido", "Regla"])
        for c in wd[1]:
            c.font = Font(bold=True)
        for r in DICCIONARIO:
            wd.append(list(r))
        for col, wdt in zip("ABCD", (24, 26, 60, 80)):
            wd.column_dimensions[col].width = wdt
        for row in wd.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
    except ImportError:
        pass
    ruta = DATOS / nombre
    wb.save(ruta)
    return ruta


# ----------------------------------------------------------------------------
def cartera_mini():
    """12 contratos sobre 9 personas. Los 8 primeros son ejercicios resueltos emitidos hoy (y = 0, prima única)
    y deben reproducir los valores del dosier, cap. 15 (i = 3 %). Los 4 últimos tienen antigüedad y primas periódicas."""
    def nac(x):  # nacido exactamente x años antes de la valoración
        return fecha_menos(FVAL, x).isoformat()
    hoy = FVAL.isoformat()
    F = []
    F.append(fila(id_contrato="M01", id_persona="A", sexo="H", fecha_nacimiento=nac(23), fecha_emision=hoy, modalidad="TEMPORAL", capital=1000000, duracion=42, tipo_prima="UNICA", interes_tecnico=3))
    F.append(fila(id_contrato="M02", id_persona="B", sexo="H", fecha_nacimiento=nac(23), fecha_emision=hoy, modalidad="TEMPORAL", capital=1000000, duracion=42, tipo_prima="UNICA", interes_tecnico=3))
    F.append(fila(id_contrato="M03", id_persona="B", sexo="H", fecha_nacimiento=nac(23), fecha_emision=hoy, modalidad="VIDA_ENTERA_DIFERIDO", capital=500000, diferimiento=42, tipo_prima="UNICA", interes_tecnico=3))
    F.append(fila(id_contrato="M04", id_persona="C", sexo="M", fecha_nacimiento=nac(7), fecha_emision=hoy, modalidad="DOTAL", capital=200000, duracion=16, tipo_prima="UNICA", interes_tecnico=3))
    F.append(fila(id_contrato="M05", id_persona="D", sexo="H", fecha_nacimiento=nac(45), fecha_emision=hoy, modalidad="MIXTO", capital=500000, duracion=17, tipo_prima="UNICA", interes_tecnico=3))
    F.append(fila(id_contrato="M06", id_persona="E", sexo="M", fecha_nacimiento=nac(45), fecha_emision=hoy, modalidad="VIDA_ENTERA_DIFERIDO", capital=300000, diferimiento=12, tipo_prima="UNICA", interes_tecnico=3))
    F.append(fila(id_contrato="M07", id_persona="F", sexo="H", fecha_nacimiento=nac(45), fecha_emision=hoy, modalidad="RENTA", capital=12000, diferimiento=20, fraccionamiento_renta=12, tipo_renta="PRE", tipo_prima="UNICA", interes_tecnico=3))
    F.append(fila(id_contrato="M08", id_persona="G", sexo="M", fecha_nacimiento=nac(25), fecha_emision=hoy, modalidad="RENTA", capital=6000, diferimiento=3, duracion=4, fraccionamiento_renta=12, tipo_renta="PRE", tipo_prima="UNICA", interes_tecnico=3))
    # Con antigüedad (y > 0) y primas periódicas
    F.append(fila(id_contrato="M09", id_persona="H", sexo="H", fecha_nacimiento="1981-06-30", fecha_emision="2016-12-31", modalidad="TEMPORAL", capital=150000, duracion=25, tipo_prima="PERIODICA", gastos_gestion=30, interes_tecnico=1))
    F.append(fila(id_contrato="M10", id_persona="H", sexo="H", fecha_nacimiento="1981-06-30", fecha_emision="2016-12-31", modalidad="RENTA", capital=9000, diferimiento=25, fraccionamiento_renta=12, tipo_prima="PERIODICA", fraccionamiento_prima=12, interes_tecnico=1))
    F.append(fila(id_contrato="M11", id_persona="I", sexo="M", fecha_nacimiento="1952-03-15", fecha_emision="2019-03-01", modalidad="RENTA", capital=18000, fraccionamiento_renta=12, tipo_renta="POS", revalorizacion=1, tipo_prima="UNICA", gastos_gestion=20, interes_tecnico=1))
    F.append(fila(id_contrato="M12", id_persona="J", sexo="H", fecha_nacimiento="1979-09-10", fecha_emision="2011-01-15", modalidad="MIXTO", capital=80000, capital_supervivencia=40000, duracion=20, tipo_prima="PERIODICA", prima=3900, interes_tecnico=2.5))
    return F


def cartera_errores():
    """Cartera con un caso de cada error, advertencia y estado no vigente (para probar la revisión de cartera)."""
    rnd = random.Random(7)
    base = generar(14, 99)
    for f in base:
        f["id_contrato"] = "OK-" + f["id_contrato"]
    def b(**kw):
        d = dict(id_contrato="", id_persona="X1", sexo="H", fecha_nacimiento="1980-05-05", fecha_emision="2015-05-05",
                 modalidad="TEMPORAL", capital=100000, duracion=20, tipo_prima="PERIODICA", interes_tecnico=2)
        d.update(kw)
        return fila(**d)
    E = [
        b(id_contrato="", id_persona="E01a"),                                   # E01 id vacío
        b(id_contrato="DUP-1", id_persona="E01b"), b(id_contrato="DUP-1", id_persona="E01c"),  # E01 duplicado (la 2.ª)
        b(id_contrato="E02", id_persona=""),                                   # E02
        b(id_contrato="E03", id_persona="E03", sexo="X"),                      # E03
        b(id_contrato="E04", id_persona="E04", fecha_nacimiento="1980-13-45"),  # E04
        b(id_contrato="E05", id_persona="E05", fecha_emision="2027-06-01"),     # E05 posterior a la valoración
        b(id_contrato="E06", id_persona="E06", modalidad="UNIT_LINKED"),        # E06
        b(id_contrato="E07", id_persona="E07", capital=-5000),                  # E07
        b(id_contrato="E08", id_persona="E08", duracion=""),                    # E08 temporal sin duración
        b(id_contrato="E09", id_persona="E09", modalidad="VIDA_ENTERA_DIFERIDO", duracion="", diferimiento=""),  # E09
        b(id_contrato="E10", id_persona="E10", modalidad="RENTA", duracion="", tipo_prima="UNICA", fraccionamiento_renta=5),  # E10
        b(id_contrato="E11", id_persona="E11", tabla="GKM95"),                  # E11
        b(id_contrato="E12", id_persona="E12", interes_tecnico=25),             # E12
        b(id_contrato="E13", id_persona="E13", fecha_nacimiento="1890-01-01", fecha_emision="1950-01-01",
          modalidad="VIDA_ENTERA", duracion=""),                                # E13 edad > ω
        b(id_contrato="E14a", id_persona="E14"), b(id_contrato="E14b", id_persona="E14", sexo="M"),  # E14 (la 2.ª)
        b(id_contrato="E15", id_persona="E15", prima="abc"),                    # E15
        b(id_contrato="E16", id_persona="E16", modalidad="RENTA", duracion=10, tipo_prima="PERIODICA"),  # E16 renta inmediata con prima periódica
        # No vigentes
        b(id_contrato="N01", id_persona="N01", estado="RESCATADO"),
        b(id_contrato="N02", id_persona="N02", fecha_emision="2000-01-01", duracion=10),
        # Advertencias (se valoran)
        b(id_contrato="W02", id_persona="W02", fecha_nacimiento="1940-02-02", fecha_emision="2020-02-02",
          modalidad="DOTAL", duracion=45, tipo_prima="UNICA"),
        b(id_contrato="W03", id_persona="W03", tabla="PER2020_Ind_2o"),
        b(id_contrato="W04", id_persona="W04", modalidad="VIDA_ENTERA", duracion=30),
        b(id_contrato="W05", id_persona="W05", duracion_pagos=40),
        b(id_contrato="W06", id_persona="W06", capital=8000000),
        b(id_contrato="W07", id_persona="W07", fecha_nacimiento="1930-01-01", fecha_emision="2018-01-01",
          modalidad="VIDA_ENTERA", duracion="", tipo_prima="UNICA"),
        b(id_contrato="W08", id_persona="W08", prima=50),                     # prima insuficiente
    ]
    return base + E


def cartera_tres_subcarteras():
    """Ejemplo de las tres subcarteras (dosier, cap. 2.4): personas de 25 años al emitir.
    1) 480 vida entera de 1 u.m. (1.000.000) emitidos hace 5 años; 2) 440 mixtos a 10 años emitidos hace 3;
    3) 590 rentas de jubilación de 100.000 ptas./mes (1.200.000 al año, mensual prepagable desde los 65) emitidas hace 4.
    i = 2,3 %. Prima única (el ejemplo solo estudia yBx)."""
    F = []
    k = 0
    for (n_c, mod, y, extra) in ((480, "VIDA_ENTERA", 5, {}), (440, "MIXTO", 3, {"duracion": 10}),
                                  (590, "RENTA", 4, {"diferimiento": 40, "fraccionamiento_renta": 12, "tipo_renta": "PRE"})):
        for _ in range(n_c):
            k += 1
            C = 1200000 if mod == "RENTA" else 1000000
            F.append(fila(id_contrato=f"PR{k:05d}", id_persona=f"Q{k:05d}", sexo="H",
                          fecha_nacimiento=fecha_menos(FVAL, 25 + y).isoformat(),
                          fecha_emision=fecha_menos(FVAL, y).isoformat(), modalidad=mod, capital=C,
                          tipo_prima="UNICA", interes_tecnico=2.3, **extra))
    return F


if __name__ == "__main__":
    salidas = []
    mini = cartera_mini()
    salidas += [escribir_csv(mini, "01_cartera_mini_12.csv"), escribir_xlsx(mini, "01_cartera_mini_12.xlsx")]
    err = cartera_errores()
    salidas += [escribir_csv(err, "02_cartera_errores.csv")]
    peq = generar(240, 2026, p_no_vigente=0.01, p_insuf=0.01)
    salidas += [escribir_csv(peq, "03_cartera_pequena.csv"), escribir_xlsx(peq, "03_cartera_pequena.xlsx")]
    pr = cartera_tres_subcarteras()
    salidas += [escribir_csv(pr, "04_cartera_tres_subcarteras.csv")]
    gr = generar(4200, 2027, p_no_vigente=0.015, p_insuf=0.005)
    salidas += [escribir_csv(gr, "05_cartera_grande.csv"), escribir_xlsx(gr, "05_cartera_grande.xlsx")]
    xl = generar(16500, 2028, p_no_vigente=0.015, p_insuf=0.005)
    salidas += [escribir_csv(xl, "06_cartera_muy_grande.csv")]
    for s, f in zip(salidas, [mini, mini, err, peq, peq, pr, gr, gr, xl]):
        print(f"{s.name:45s} {len(f):>6} filas  {len({r['id_persona'] for r in f}):>6} personas  {s.stat().st_size/1024:8.1f} KB")
