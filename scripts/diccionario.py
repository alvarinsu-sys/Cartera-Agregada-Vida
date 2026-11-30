# -*- coding: utf-8 -*-
"""Diccionario de datos de la cartera de entrada (una fila = un contrato).
Fuente única: lo usan el dosier técnico (cap. 12) y la hoja «diccionario» de los Excel."""

DICCIONARIO = [
    ("id_contrato", "Obligatorio",
     "Identificador único del contrato (texto).",
     "Vacío o repetido → error E01 (se excluye la fila; si está repetido, se valora la primera aparición)."),
    ("id_persona", "Obligatorio",
     "Identificador de la persona asegurada (cabeza). Varios contratos pueden compartir persona.",
     "Vacío → E02. Los contratos de una misma persona dependen de la misma vida: se agregan antes de calcular "
     "la varianza (no se suman varianzas). Todos deben tener el mismo sexo y la misma fecha de nacimiento (si no, E14 en las filas discrepantes)."),
    ("sexo", "Obligatorio",
     "H (hombre) o M (mujer). Se aceptan también Hombre/Mujer, V (varón) y F.",
     "Otro valor → E03. Selecciona la columna de la tabla de mortalidad."),
    ("fecha_nacimiento", "Obligatorio",
     "Fecha de nacimiento (AAAA-MM-DD, DD/MM/AAAA o fecha de Excel).",
     "Inválida o posterior a la fecha de valoración → E04. Da la edad actuarial a la valoración x' = redondeo(años exactos) "
     "y el año de nacimiento para el ajuste generacional de las PER2020."),
    ("fecha_emision", "Obligatorio",
     "Fecha de efecto del contrato.",
     "Inválida o posterior a la valoración → E05; anterior al nacimiento → E04. Antigüedad y = redondeo(años exactos hasta la valoración); "
     "edad de emisión x = x' − y. Si y ≥ duración total, el contrato está vencido (N02, no se valora)."),
    ("modalidad", "Obligatorio",
     "TEMPORAL · VIDA_ENTERA · DOTAL (capital diferido) · MIXTO · DIFERIDO_TEMPORAL · VIDA_ENTERA_DIFERIDO · RENTA.",
     "Otro valor → E06. Determina la variable aleatoria yBx (cap. 4 del dosier) y la tabla por defecto: "
     "riesgo (TEMPORAL, VIDA_ENTERA, MIXTO y diferidos de fallecimiento) → PASEM2020_General_2o; supervivencia (DOTAL, RENTA) → PER2020_Ind_2o."),
    ("capital", "Obligatorio",
     "Suma asegurada C en euros. En RENTA es la cuantía ANUAL de la renta (12.000 = 1.000 €/mes).",
     "No numérico o ≤ 0 → E07. Más de 5 M€ → advertencia W06 (concentración)."),
    ("capital_supervivencia", "Opcional (solo MIXTO)",
     "Capital que se paga si vive al vencimiento del mixto.",
     "Vacío → igual a capital. Negativo → E07. En otras modalidades se ignora."),
    ("duracion", "Condicional",
     "n, en años enteros. Obligatoria en TEMPORAL, DOTAL, MIXTO y DIFERIDO_TEMPORAL (años de cobertura tras el diferimiento). "
     "En RENTA: número de años de pago; vacía = renta vitalicia.",
     "Ausente donde es obligatoria, no entera o < 1 → E08. En VIDA_ENTERA y VIDA_ENTERA_DIFERIDO se ignora (W04)."),
    ("diferimiento", "Condicional",
     "m, en años enteros. Obligatorio en DIFERIDO_TEMPORAL y VIDA_ENTERA_DIFERIDO; opcional en RENTA (vacío = 0, inmediata).",
     "Ausente donde es obligatorio o negativo → E09. En el resto de modalidades se ignora (W04)."),
    ("fraccionamiento_renta", "Opcional (solo RENTA)",
     "Pagos por año de la renta: 1, 2, 3, 4, 6 o 12. Cada pago vale capital/m.",
     "Vacío → 1. Otro valor → E10. Con m > 1 se usa la rejilla mensual e interpolación lineal de lx dentro del año."),
    ("tipo_renta", "Opcional (solo RENTA)",
     "PRE (prepagable: el primer pago se hace al inicio del periodo) o POS (pospagable).",
     "Vacío → PRE. Otro valor → E10."),
    ("revalorizacion", "Opcional (solo RENTA)",
     "Crecimiento anual de la renta en %, geométrico (2 = +2 % cada año de renta).",
     "Vacío → 0. Fuera de [−10, 20] → E12."),
    ("tipo_prima", "Opcional",
     "UNICA (ya cobrada en la emisión) o PERIODICA (primas niveladas pendientes).",
     "Vacío → UNICA en las rentas inmediatas y PERIODICA en el resto. Una renta inmediata con prima periódica → E16. "
     "Con UNICA el proceso de primas pendientes es yIx = 0."),
    ("prima", "Opcional",
     "Prima ANUAL (suma de las fracciones del año) en euros. Se interpreta como prima de inventario Pⁱ.",
     "No numérica o negativa → E15. Vacía y PERIODICA → se calcula por el principio de equivalencia en la emisión, "
     "E[0B] + E[0Gⁱ] = Pⁱ·E[0I(1)], con la base técnica del contrato. Declarada < 95 % de esa prima → W08 (insuficiencia de prima)."),
    ("duracion_pagos", "Opcional",
     "Años de pago de las primas periódicas.",
     "Vacío → toda la cobertura (vida entera: hasta el fallecimiento); en VIDA_ENTERA_DIFERIDO y RENTA diferida, durante el diferimiento. "
     "Mayor que la cobertura (o que el diferimiento en rentas) → W05 y se trunca. No entero o < 1 → E08."),
    ("fraccionamiento_prima", "Opcional",
     "Fracciones de prima por año: 1, 2, 3, 4, 6 o 12 (cada fracción = prima/m, prepagable).",
     "Vacío → 1. Otro valor → E10."),
    ("gastos_gestion", "Opcional",
     "Gasto interno de administración en € por año, prepagable mientras el contrato está en vigor y la persona vive (proceso yGⁱx).",
     "Vacío → 0. Negativo o no numérico → E15. El escenario «gastos +10 %» lo multiplica por 1,10."),
    ("interes_tecnico", "Opcional",
     "Tipo de interés técnico anual efectivo del contrato, en % (2,5 = 2,5 %).",
     "Vacío → interés global elegido en la herramienta. Fuera de [−2, 15] → E12. Los escenarios de tipos desplazan todos los tipos a la vez."),
    ("tabla", "Opcional",
     "Tabla de mortalidad del contrato. Códigos: PER2020_Ind_2o, PER2020_Col_2o, PASEM2020_General_2o, PASEM2020_Decesos_2o, "
     "PER2020_Ind_1er, PER2020_Col_1er, PASEM2020_Rel_1er, PASEM2020_NoRel_1er, PASEM2020_Decesos_1er (Resolución DGSFP 17/12/2020, "
     "BOE-A-2020-17154) y PE80 (tabla histórica).",
     "Vacío → por defecto según modalidad (ver modalidad). Código desconocido → E11 (no distingue mayúsculas). Tabla de supervivencia en un "
     "seguro de riesgo, o al revés → W03. Las PER son generacionales: q = q_base·exp(−λx·(año nac. + x − 2012)); PASEM y PE-80, de periodo. "
     "ω = 120 (PE-80: ω = 100, q0 = q1). Edad a la valoración > ω o edad de emisión < 0 → E13. La herramienta puede forzar una tabla, "
     "el 1.er o el 2.º orden para toda la cartera."),
    ("estado", "Opcional",
     "VIGENTE, FALLECIDO, RESCATADO, VENCIDO, ANULADO o REDUCIDO.",
     "Vacío → VIGENTE. Solo se valoran los VIGENTE; el resto se cuenta como no vigente (N01). Otro valor → E16."),
]

REGLAS = [
    # (código, nivel, descripción, efecto)
    ("E01", "Error", "id_contrato vacío o duplicado", "Se excluye la fila (en duplicados, la segunda y siguientes)"),
    ("E02", "Error", "id_persona vacío", "Se excluye la fila"),
    ("E03", "Error", "sexo no reconocido", "Se excluye la fila"),
    ("E04", "Error", "fecha de nacimiento inválida, futura o posterior a la emisión", "Se excluye la fila"),
    ("E05", "Error", "fecha de emisión inválida o posterior a la valoración", "Se excluye la fila"),
    ("E06", "Error", "modalidad no reconocida", "Se excluye la fila"),
    ("E07", "Error", "capital (o capital de supervivencia) no válido", "Se excluye la fila"),
    ("E08", "Error", "duración (o duración de pagos) obligatoria ausente, no entera o < 1", "Se excluye la fila"),
    ("E09", "Error", "diferimiento obligatorio ausente o negativo", "Se excluye la fila"),
    ("E10", "Error", "fraccionamiento o tipo de renta no admitido", "Se excluye la fila"),
    ("E11", "Error", "tabla de mortalidad desconocida", "Se excluye la fila"),
    ("E12", "Error", "interés técnico o revalorización fuera de rango", "Se excluye la fila"),
    ("E13", "Error", "edad a la valoración superior a ω (o edad de emisión negativa)", "Se excluye la fila"),
    ("E14", "Error", "misma persona con distinto sexo o fecha de nacimiento", "Se excluye la fila discrepante"),
    ("E15", "Error", "prima, tipo de prima o gastos no válidos", "Se excluye la fila"),
    ("E16", "Error", "renta inmediata con prima periódica, o estado desconocido", "Se excluye la fila"),
    ("N01", "No vigente", "estado distinto de VIGENTE", "No se valora (se informa)"),
    ("N02", "No vigente", "contrato vencido a la fecha de valoración (y ≥ duración total)", "No se valora (se informa)"),
    ("W02", "Advertencia", "la cobertura llega más allá de ω", "Se valora; a partir de ω la supervivencia es 0"),
    ("W03", "Advertencia", "tabla de supervivencia en un seguro de riesgo, o al revés", "Se valora con la tabla indicada"),
    ("W04", "Advertencia", "campo informado que no aplica a la modalidad", "Se ignora el campo"),
    ("W05", "Advertencia", "duración de pagos mayor que la cobertura o el diferimiento", "Se trunca"),
    ("W06", "Advertencia", "capital superior a 5 M€", "Se valora; aparece en concentración"),
    ("W07", "Advertencia", "edad de emisión atípica (> 85, o < 14 en un seguro de riesgo)", "Se valora"),
    ("W08", "Advertencia", "prima declarada inferior al 95 % de la prima de equivalencia", "Se valora con la prima declarada"),
]
