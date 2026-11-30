# Cartera agregada de vida · valoración y riesgo

Autor: **Álvaro Insua Muñoz** · Máster en Ciencias Actuariales y Financieras (UC3M)

**[Abrir la web](https://alvarinsu-sys.github.io/Cartera-Agregada-Vida/)** · **[Leer el dosier técnico (PDF)](DOSIER_TECNICO_Obligaciones_Agregadas.pdf)**

Herramienta web que lee una cartera de seguros de vida y rentas, valora cada contrato y estudia la obligación agregada: su distribución, su riesgo y su evolución.

La variable de cada contrato es la obligación neta `L = B + G − I` (prestaciones + gastos − primas pendientes). La de la cartera es la suma `O = Σ L`. También se pueden estudiar solo las prestaciones brutas.

## Dosier técnico

El [**dosier técnico**](DOSIER_TECNICO_Obligaciones_Agregadas.pdf) recopila todos los contenidos en los que se basa la herramienta:

| Contenido | Capítulos |
|---|---|
| Objeto, alcance y normativa | 1 |
| Prestaciones, primas, gastos y reservas | 2 |
| Bases técnicas e hipótesis | 3 |
| Modalidades de seguros y rentas, y prima de equivalencia | 4 |
| Distribución de cada contrato y persona, y agregación de la cartera | 5 y 6 |
| Flujos y run-off | 7 y 8 |
| VaR, TVaR, SCR, Monte Carlo y escenarios | 9 a 11 |
| Reglas de validación y diccionario de datos | 12 y 13 |
| Carteras de prueba y verificación | 14 y 15 |
| Guía de conceptos | 16 |
| Limitaciones y posibles ampliaciones | 17 |

## Qué hace

- **Revisión de cartera**: 25 reglas de validación que distinguen errores, advertencias y contratos no vigentes.
- **Valoración**: esperanza, desviación típica, asimetría y curtosis de seguros temporales, de vida entera, mixtos, dotales y diferidos, y de rentas.
- **Distribución**: aproximación normal y Normal Power, con indicadores de calidad (cota de Berry-Esseen y cabezas efectivas).
- **Subcarteras**: peso de cada grupo en el valor esperado y en el riesgo, con la descomposición de Euler.
- **Flujos y run-off**: prestaciones y primas esperadas por año, duraciones y evolución de la provisión.
- **Riesgo**: VaR, TVaR, SCR (como VaR − E[O]) y probabilidad de que baste un importe.
- **Monte Carlo**: simulación por transformada inversa con semilla, contraste con el cálculo exacto e intervalos para los cuantiles.
- **Escenarios**: 12 escenarios con cambios de interés, mortalidad, longevidad, gastos, catástrofe y bases técnicas, además de uno personalizado.

## Carteras de prueba

Los datos son **ficticios**: no corresponden a personas reales. Están en [`datos/`](datos) y se cargan desde la pestaña *Datos*. El capítulo 14 del dosier explica cómo se han generado.

| Archivo | Filas | Para qué sirve |
|---|---:|---|
| `01_cartera_mini_12.csv` | 12 | Ejercicios resueltos y contratos con antigüedad |
| `02_cartera_errores.csv` | 43 | Probar la revisión de cartera |
| `03_cartera_pequena.csv` | 269 | Cartera que se abre al inicio |
| `04_cartera_tres_subcarteras.csv` | 1.510 | Ejemplo con tres subcarteras (dosier, cap. 2.4) |
| `05_cartera_grande.csv` | 4.606 | Cartera de trabajo |
| `06_cartera_muy_grande.csv` | 18.132 | Prueba de carga |

Las carteras 01, 03 y 05 están también en Excel. Se puede cargar una cartera propia en CSV o Excel, con una fila por contrato. Los 21 campos se describen en la pestaña *Bases técnicas* y en el capítulo 13 del dosier.

## Hipótesis principales

El detalle está en los capítulos 3 a 5 del dosier.

- Tablas PER2020 y PASEM2020 de la [Resolución de la DGSFP de 17 de diciembre de 2020 (BOE-A-2020-17154)](https://www.boe.es/buscar/doc.php?id=BOE-A-2020-17154). También incluye la tabla histórica PE-80.
- Por defecto se usa el 2.º orden: PASEM General para riesgo y PER Individuales para supervivencia.
- Capital por fallecimiento pagadero al final del año de fallecimiento.
- Edades y antigüedades redondeadas a años enteros. Para edades no enteras, interpolación lineal de lx.
- Las personas son independientes entre sí. Los contratos de una misma persona dependen de una única vida.

## Verificación

[`scripts/`](scripts) contiene un motor de referencia en Python (`motor.py`) para contrastar los resultados de la web. **La web no necesita estos scripts para funcionar**: sirven para repetir las comprobaciones del capítulo 15 y generar los datos, la web y el dosier.

Con Python 3 y los paquetes `openpyxl`, `reportlab`, `matplotlib` y `pillow`:

```
cd scripts
python test_ejercicios.py
python generar_carteras.py
python resultados_referencia.py
python construir_web.py
python dosier.py
```

Estos comandos sobrescriben los archivos generados. `verificacion_web.json` guarda la comparación entre la web y el motor del 29/10/2026 y no se recalcula con ellos.

## Limitaciones

- Con pocas cabezas efectivas, la aproximación normal puede ser débil. La web lo avisa y recomienda usar Monte Carlo.
- El SCR y los escenarios son simplificados: no sustituyen el cálculo regulatorio de Solvencia II.
- No se modelizan rescates, caídas de cartera, participación en beneficios ni reaseguro.

## Uso

No necesita instalación. Para que carguen las carteras de prueba, `datos/` debe estar junto a `index.html` y la página debe abrirse desde un servidor web, como GitHub Pages. Para probarla en local, ejecuta este comando en la carpeta del repositorio:

```
python -m http.server
```

Después, abre `http://localhost:8000`. La página necesita conexión para cargar SheetJS (lectura de Excel) y las fuentes.

Herramienta de estudio; no sustituye las bases técnicas de una entidad aseguradora. Código bajo licencia [MIT](LICENSE).
