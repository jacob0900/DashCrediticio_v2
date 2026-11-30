"""Pagina 2. EDA, datos y preprocesamiento (rubrica: criterio 2, 3 de 20 minutos).

Orden de lectura:

1. Fuente y estructura de los datos.
2. Las variables mas determinantes para el modelo y el criterio con que se eligen
   (|SHAP| medio de XGBoost, ``dashboard_data/shap_global.json``).
3. Estadistica descriptiva, atipicos y faltantes de esas variables
   (``dashboard_data/eda_descriptivos.json``).
4. Explorador con filtros: distribuciones, mora por categoria, faltantes y
   relaciones entre variables. Los filtros suman celdas ya agregadas por
   ``scripts/preparar_dashboard_resultados.py`` (contrato x ingreso x edad x EXT_SOURCE_1).
5. Transformaciones y prevencion de fuga de informacion.
"""
from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
from dash import Input, Output, callback, html

from src import plots
from src import servicio as sv
from src import theme as th
from src import ui

dash.register_page(__name__, path="/eda", name="Exploración EDA", title="Exploración | Riesgo de incumplimiento")

FILTROS = (("contrato", "Tipo de contrato"), ("ingreso", "Tipo de ingreso"),
           ("edad", "Tramo de edad"), ("ext1", "Dato EXT_SOURCE_1"))
ORDEN_EDAD = ["<30", "30-39", "40-49", "50-59", "60+"]
NIVELES = {"<30": "Menos de 30 años", "30-39": "30 a 39 años", "40-49": "40 a 49 años", "50-59": "50 a 59 años",
           "60+": "60 años o más", "falta": "Falta", "presente": "Presente"}
CATEGORIAS = {"NAME_EDUCATION_TYPE": "Nivel educativo", "NAME_HOUSING_TYPE": "Tipo de vivienda",
              "OCCUPATION_TYPE": "Ocupación", "ORGANIZATION_TYPE": "Tipo de organización",
              "NAME_INCOME_TYPE": "Tipo de ingreso", "NAME_CONTRACT_TYPE": "Tipo de contrato"}
MIN_SELECCION = 100      # con menos solicitudes no se dibuja la distribucion
MIN_NIVEL = 50           # niveles con menos solicitudes no entran en la tasa de mora
# Embudo de seleccion de variables del capitulo 01 (salida impresa de la seccion 3.5.7 de
# 01_datos_y_linea_base.ipynb; ningun criterio uso TARGET).
EMBUDO = (("Tras unir las tablas", 893, "—"), ("Estabilidad entre entrenamiento y prueba", 594, "−299 por PSI, KS o cobertura"),
          ("Varianza", 526, "−68 constantes o casi constantes"), ("Redundancia", 466, "−60 por |r| > 0.95"))


def _opciones(dim: str) -> list:
    """Niveles de un filtro: los de errores_subgrupo.csv y, si existen, los de las celdas del EDA."""
    niveles = []
    try:
        err = sv.tabla("errores_subgrupo.csv")
        niveles = [str(v) for v in err.loc[err["grupo"] == sv.GRUPO_DE[dim], "nivel"]]
    except Exception:
        pass
    if sv.existe("eda_celdas.csv"):
        niveles += sorted(set(sv.datos_csv("eda_celdas.csv")[dim].astype(str)) - set(niveles) - {"sin dato"})
    if dim == "edad":
        niveles = sorted(niveles, key=lambda v: ORDEN_EDAD.index(v) if v in ORDEN_EDAD else 99)
    return [{"label": "Todos", "value": "todos"}] + [{"label": NIVELES.get(v, v), "value": v} for v in niveles]


def _selector(id_: str, rotulo: str, opciones: list, valor, deshabilitado: bool = False) -> html.Div:
    return html.Div([dbc.Label(rotulo, html_for=id_),
                     dbc.Select(id=id_, options=opciones, value=valor, disabled=deshabilitado)])


# ---------------------------------------------------------------------------
# Secciones estaticas
# ---------------------------------------------------------------------------
def seccion_estructura():
    r = sv.resumen()
    desc = sv.datos_json("eda_descriptivos.json") if sv.existe("eda_descriptivos.json") else {}
    est = desc.get("estructura", {})
    eda = r.get("eda") or {}
    return html.Section(className="bloque", children=[
        html.H2("1. Fuente y estructura", className="seccion-titulo"),
        html.Div(className="kpis", children=[
            ui.kpi("Solicitudes", f"{r['n_total']:,}", nota=f"Desarrollo {r['n_desarrollo']:,} (80 %) y prueba {r['n_prueba']:,} (20 %), "
                                                           "partición estratificada."),
            ui.kpi("Variable objetivo", th.pct(r["prevalencia"], 2),
                   nota=(f"TARGET = 1 (dificultades de pago): {est['n_mora_desarrollo']:,} de {est['n_desarrollo']:,} en el "
                         f"desarrollo, {(est['n_desarrollo'] - est['n_mora_desarrollo']) / est['n_mora_desarrollo']:.1f} pagos por "
                         "cada incumplimiento.") if est else "TARGET = 1: dificultades de pago."),
            ui.kpi("Variables de entrada", f"{r['n_columnas_e3']}",
                   nota=(f"{est['n_cuantitativas']} cuantitativas y {est['n_cualitativas']} cualitativas, tras el embudo de selección."
                         if est else "Entradas de los modelos del E3.")),
            ui.kpi("Faltantes", f"{eda['n_sobre_50_faltantes']} de {eda.get('n_columnas_faltantes', r['n_columnas_e3'])}" if eda else "N/D",
                   nota="Columnas con más de la mitad de sus valores vacíos en el desarrollo."),
        ]),
        html.Div(className="rejilla-2", children=[
            html.Section(className="panel", children=[
                html.H3("De dónde salen los datos"),
                html.P(["Competencia ", html.I("Home Credit Default Risk"), " (Kaggle, 2018). Una fila es una solicitud de crédito "
                        "(SK_ID_CURR). Se usan application_train y los agregados por cliente de bureau, previous_application, "
                        "installments_payments y POS_CASH_balance. No hay fechas: las variables DAYS_* son relativas a la solicitud. "
                        "Solo hay clientes atendidos: de los rechazados no existe información."], className="nota-grande"),
                html.P("Fuente: DATA_STATEMENT.md.", className="nota"),
            ]),
            html.Section(className="panel", children=[
                html.H3("Embudo de selección de variables"),
                html.Div(className="tabla-envoltura", children=html.Table(className="tabla-simple", children=[
                    html.Thead(html.Tr([html.Th("Paso"), html.Th("Variables numéricas"), html.Th("Motivo")])),
                    html.Tbody([html.Tr([html.Td(a), html.Td(f"{b:,}", className="num"), html.Td(c)]) for a, b, c in EMBUDO])])),
                html.P("Ningún criterio del embudo usó TARGET, de modo que no introduce fuga. A las 466 numéricas se suman el "
                       "indicador DAYS_EMPLOYED_ANOM y las 16 cualitativas: 483 entradas. Fuente: 01_datos_y_linea_base.ipynb, "
                       "sección 3.5.7.", className="nota"),
            ]),
        ]),
    ])


def _fmt(v: dict, clave: str) -> str:
    """Valor de un descriptivo en las unidades legibles de la variable."""
    x = v.get(clave)
    if x is None:
        return "—"
    c = v["variable"]
    if c in ("DAYS_BIRTH", "DAYS_EMPLOYED"):
        return f"{-x / 365.25:,.1f} años"
    if c.startswith("DAYS_") or "_DAYS_" in c:
        return f"{x:,.0f} d"
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    return f"{x:,.3f}" if abs(x) < 10 else f"{x:,.1f}"


def seccion_variables():
    if not (sv.existe("shap_global.json") and sv.existe("eda_descriptivos.json")):
        return html.Section(className="bloque", children=[
            html.H2("2. Las variables que más determinan el riesgo", className="seccion-titulo"),
            ui.nd("Variables determinantes", "Faltan shap_global.json y eda_descriptivos.json (requieren los datos de Home Credit).")])
    desc = sv.datos_json("eda_descriptivos.json")
    sg = sv.datos_json("shap_global.json")
    variables = desc["variables"]
    filas = []
    for v in variables:
        if v["tipo"] == "numerica":
            invertido = v["variable"] in ("DAYS_BIRTH", "DAYS_EMPLOYED")      # dias negativos: p99 es el valor menor en años
            forma = f"{_fmt(v, 'p99')} a {_fmt(v, 'p1')}" if invertido else f"{_fmt(v, 'p1')} a {_fmt(v, 'p99')}"
            centro = _fmt(v, "mediana")
            atip = f"{v['pct_atipicos']:.1f} %"
            rel = "0.000" if abs(v["spearman_mora"]) < 5e-4 else f"{v['spearman_mora']:+.3f}"
        else:
            forma = f"{v['n_niveles']} niveles"
            centro = f"{v['moda']} ({v['pct_moda']:.0f} %)"
            atip = "—"
            rel = f"{v['mora_max_nivel']}: {v['mora_max']:.1f} %; {v['mora_min_nivel']}: {v['mora_min']:.1f} %"
        falt = f"{v['pct_faltantes']:.1f} %" + (f" (mora {v['mora_si_falta']:.1f} %)" if v["pct_faltantes"] >= 1 else "")
        filas.append(html.Tr([html.Td(f"{v['puesto']}. {v['etiqueta']}", title=v["variable"]), html.Td(centro, className="num"),
                              html.Td(forma, className="num"), html.Td(falt, className="num"), html.Td(atip, className="num"),
                              html.Td(rel, className="num" if v["tipo"] == "numerica" else None)]))
    anom = desc["estructura"]["days_employed_anom"]
    sensibles = sg.get("otras", 0.0)
    numericas = [v for v in variables if v["tipo"] == "numerica"]
    rho_max = max(abs(v["spearman_mora"]) for v in numericas)
    plana = min(numericas, key=lambda v: abs(v["spearman_mora"]))
    return html.Section(className="bloque", children=[
        html.H2("2. Las variables que más determinan el riesgo", className="seccion-titulo"),
        html.Div(className="rejilla-2", children=[
            ui.panel("eda-imp"),
            html.Section(className="panel criterio", children=[
                html.H3("Criterio de selección"),
                html.Ol(className="lista", children=[
                    html.Li([html.B("Medida: "), "media del valor absoluto de SHAP de XGBoost (el modelo que predice en el simulador) en "
                             f"{sg['n']:,} solicitudes elegidas al azar del desarrollo. Mide cuánto mueve cada variable la predicción, "
                             "en promedio y en escala logit."]),
                    html.Li([html.B("Por qué SHAP y no correlación: "), f"la señal es débil y no lineal: entre estas 8, ninguna pasa "
                             f"de |ρ| = {rho_max:.2f} con la mora, y «{plana['etiqueta']}» tiene ρ = {abs(plana['spearman_mora']):.3f} pero es "
                             f"la {plana['puesto']}.ª más determinante. SHAP capta umbrales e interacciones que una correlación no ve, y "
                             "es exacto para árboles (TreeSHAP)."]),
                    html.Li([html.B("Agregación: "), "las indicadoras de una categórica se suman en su variable original."]),
                    html.Li([html.B("Exclusiones: "), "las variables sensibles (sexo, estado civil, hijos y tamaño de la familia) no se "
                             f"muestran; su peso conjunto es {sensibles:.3f}."]),
                ]),
                html.P("Las mismas variables encabezan el formulario del simulador. Fuente: dashboard_data/shap_global.json.",
                       className="nota"),
            ]),
        ]),
        html.Section(className="panel", children=[
            html.H3("Estadística descriptiva de las 8 variables"),
            html.P("Desarrollo completo (246,008 solicitudes). Atípicos: valores fuera de [Q1 − 1.5·RIC, Q3 + 1.5·RIC] (regla de "
                   "Tukey). ρ: correlación de Spearman con la mora; en la categórica, el nivel de mayor y el de menor mora. "
                   "Fuente: dashboard_data/eda_descriptivos.json.", className="nota"),
            html.Div(className="tabla-envoltura", children=html.Table(className="tabla-simple tabla-datos", children=[
                html.Thead(html.Tr([html.Th("Variable"), html.Th("Mediana / moda"), html.Th("Rango p1–p99"), html.Th("Faltantes"),
                                    html.Th("Atípicos"), html.Th("Relación con la mora")])),
                html.Tbody(filas)])),
        ]),
        html.Div(className="rejilla-2", children=[
            html.Section(className="panel", children=[
                html.H3("Un valor anómalo que resultó informativo"),
                html.P([f"En {anom['n']:,} solicitudes del desarrollo ({anom['pct']:.1f} %) la antigüedad laboral vale 365,243 días "
                        "(unos mil años), un código de la fuente y no un dato real. Se trató como faltante y se marcó con el "
                        "indicador DAYS_EMPLOYED_ANOM. Ese grupo tiene ", html.B(f"{anom['mora_anom']:.2f} % de mora"),
                        f" frente a {anom['mora_resto']:.2f} % del resto: borrarlo habría perdido información."], className="nota-grande"),
                html.P("Fuente: dashboard_data/eda_descriptivos.json (calculado sobre datos/desarrollo.parquet).", className="nota"),
            ]),
            html.Section(className="panel", children=[
                html.H3("Qué se hizo con los atípicos"),
                html.P(["No se eliminaron filas ni se recortaron valores. Los modelos de árboles cortan por cuantiles y no dependen de "
                        "la escala; para los lineales, la estandarización acota su efecto. Ejemplo: la deuda relativa en buró tiene "
                        "mediana ", html.B(_fmt(next(v for v in variables if v['variable'] == 'BURO_DEUDA_REL_SUM'), 'mediana')),
                        " y máximo ", html.B(_fmt(next(v for v in variables if v['variable'] == 'BURO_DEUDA_REL_SUM'), 'max')), "."]
                       if any(v["variable"] == "BURO_DEUDA_REL_SUM" for v in variables) else
                       "No se eliminaron filas ni se recortaron valores.", className="nota-grande"),
                html.P("Fuente: src/preprocesamiento.py y dashboard_data/eda_descriptivos.json.", className="nota"),
            ]),
        ]),
    ])


def seccion_transformaciones():
    try:
        fuga = pd.read_csv(sv.RAIZ / "resultados_e4" / "auditoria_fuga.csv")
        tabla = html.Div(className="tabla-envoltura", children=html.Table(className="tabla-simple", children=[
            html.Thead(html.Tr([html.Th("Prueba"), html.Th("Resultado"), html.Th("")])),
            html.Tbody([html.Tr([html.Td(f["fuente de fuga"]), html.Td(f["resultado"]),
                                 html.Td("Pasa" if str(f["supera"]) == "True" else "No pasa",
                                         className="estado-bien" if str(f["supera"]) == "True" else "estado-mal")])
                        for _, f in fuga.iterrows()])]))
    except Exception as e:                      # noqa: BLE001
        tabla = ui.nd("Auditoría de fuga", f"No se pudo leer resultados_e4/auditoria_fuga.csv: {e}")
    return html.Section(className="bloque", children=[
        html.H2("4. Transformaciones y prevención de fuga", className="seccion-titulo"),
        html.Div(className="rejilla-2", children=[
            html.Section(className="panel", children=[
                html.H3("Transformaciones y por qué"),
                html.Div(className="tabla-envoltura", children=html.Table(className="tabla-simple", children=[
                    html.Thead(html.Tr([html.Th("Paso"), html.Th("Justificación")])),
                    html.Tbody([html.Tr([html.Td(a), html.Td(b)]) for a, b in (
                        ("Agregados por cliente de las tablas de historial", "Llevar el historial a una fila por solicitud."),
                        ("Embudo: estabilidad, varianza y redundancia", "Quitar variables inestables entre particiones, constantes "
                                                                         "o duplicadas, sin mirar TARGET."),
                        ("365,243 → faltante + indicador", "Es un código, no un dato; el indicador conserva su información."),
                        ("Imputación por mediana (numéricas)", "Robusta a los atípicos que abundan en montos."),
                        ("«Desconocido» + indicadoras (categóricas)", "El faltante puede ser informativo; niveles con menos de 20 "
                                                                       "casos se agrupan."),
                        ("Estandarización", "Escalas comparables para la penalización L¹ y la logística."),
                    )])])),
                html.P("Todo se ajusta dentro de cada pliegue, solo con su entrenamiento. Fuentes: src/preprocesamiento.py y "
                       "01_datos_y_linea_base.ipynb.", className="nota"),
            ]),
            html.Section(className="panel", children=[
                html.H3("Auditoría de fuga de información"),
                tabla,
                html.P("Fuente: resultados_e4/auditoria_fuga.csv.", className="nota"),
            ]),
        ]),
    ])


def seccion_explorador():
    bins = sv.datos_json("eda_bins.json") if sv.existe("eda_bins.json") else {}
    variables = [{"label": v["etiqueta"], "value": k} for k, v in bins.items()]
    categorias = []
    if sv.existe("eda_categorias.csv"):
        presentes = set(sv.datos_csv("eda_categorias.csv")["variable"])
        categorias = [{"label": n, "value": k} for k, n in CATEGORIAS.items() if k in presentes]
    nota_filtros = ("Suman celdas agregadas del desarrollo. No hay filas individuales." if sv.existe("eda_celdas.csv") else
                    "Conteos de la prueba (errores_subgrupo.csv), un filtro a la vez. No hay filas individuales.")
    filtros = html.Aside(className="filtros", children=[
        html.H2("Filtros"),
        html.P(nota_filtros, className="nota"),
        *[_selector(f"eda-{dim}", rotulo, _opciones(dim), "todos") for dim, rotulo in FILTROS],
        html.Hr(),
        _selector("eda-variable", "Variable de la distribución", variables, variables[0]["value"] if variables else None,
                  deshabilitado=not variables),
        _selector("eda-categoria", "Categoría de la tasa de mora", categorias, categorias[0]["value"] if categorias else None,
                  deshabilitado=not categorias),
        dbc.Button("Quitar filtros", id="eda-quitar", color="secondary", outline=True, n_clicks=0),
    ])
    return html.Section(className="bloque", children=[
        html.H2("3. Distribuciones, faltantes y relaciones por subgrupo", className="seccion-titulo"),
        html.P("Elija un subgrupo: las cifras y los cuatro gráficos se recalculan.", className="nota-grande"),
        html.Div(className="eda", children=[
            filtros,
            html.Div(className="eda-cuerpo", children=[
                html.Div(id="eda-alerta"),
                html.Div(id="eda-kpis", className="kpis"),
                html.Div(id="eda-ins-seleccion", className="insight"),
                html.Div(className="rejilla-2", children=[ui.panel("eda-hist"), ui.panel("eda-cat")]),
                ui.panel("eda-falt"),
                ui.panel("eda-corr"),
            ]),
        ]),
    ])


def layout(**_):
    return html.Div(className="pagina", children=[
        html.Div(className="pagina-cabeza", children=[
            html.H1("Los datos: de dónde salen, qué variables pesan y cómo se prepararon"),
            html.P("Fuente y estructura, las variables más determinantes para el modelo con su criterio de selección, sus "
                   "descriptivos y atípicos, un explorador por subgrupo y las transformaciones con su prueba de que no hay fuga."),
        ]),
        ui.seguro(seccion_estructura, "la estructura de los datos"),
        ui.seguro(seccion_variables, "las variables determinantes"),
        ui.seguro(seccion_explorador, "el explorador"),
        ui.seguro(seccion_transformaciones, "las transformaciones"),
    ])


# ---------------------------------------------------------------------------
# Piezas del callback: cada una devuelve (figura, titulo, nota) y nunca lanza
# ---------------------------------------------------------------------------
def _vacia(tema: str, e: Exception | str) -> tuple:
    msg = str(e)
    if isinstance(e, sv.FaltaArchivo):        # agregado que solo se calcula con datos/: no se estima
        return (plots.figura_vacia(tema, "N/D: requiere los datos de Home Credit (datos/)", alto=200), "No disponible (N/D)",
                f"{msg} No se sustituye por estimaciones.")
    return plots.figura_vacia(tema, msg if len(msg) < 90 else msg[:88] + "…", alto=200), "Sin datos para este panel", msg


def _conteos_prueba(activos: set):
    """Solicitudes y casos de mora de la prueba desde ``errores_subgrupo.csv`` (datos reales).

    Ese archivo es unidimensional: hay conteos para el total y para un filtro a la vez,
    no para cruces. Devuelve ``(n_sel, mora_sel, n_total, mora_total)``; ``n_sel`` y
    ``mora_sel`` son ``None`` con dos o mas filtros."""
    err = sv.tabla("errores_subgrupo.csv")
    contrato = err[err["grupo"] == "tipo_contrato"]          # sus niveles cubren toda la prueba
    n_total = int(contrato["n"].sum())
    mora_total = int(round(float((contrato["n"] * contrato["tasa_mora"]).sum())))
    if not activos:
        return n_total, mora_total, n_total, mora_total
    if len(activos) > 1:
        return None, None, n_total, mora_total
    g, nivel = next(iter(activos))
    f = err[(err["grupo"] == g) & (err["nivel"].astype(str) == nivel)]
    if f.empty:
        return None, None, n_total, mora_total
    f = f.iloc[0]
    return int(f["n"]), int(round(float(f["n"] * f["tasa_mora"]))), n_total, mora_total


def _de(particion: str) -> str:
    return "del desarrollo" if particion == "desarrollo" else "de la prueba"


def _mediana(n: np.ndarray, centros: np.ndarray) -> float:
    acum = np.cumsum(n) / max(n.sum(), 1)
    return float(centros[min(int(np.searchsorted(acum, 0.5)), len(centros) - 1)])


def _distribucion(filtros: dict, variable: str, n_sel: int, tema: str) -> tuple:
    try:
        bins = sv.datos_json("eda_bins.json")
        variable = variable if variable in bins else next(iter(bins))
        info = bins[variable]
        if n_sel < MIN_SELECCION:
            return _vacia(tema, f"La selección tiene menos de {MIN_SELECCION} solicitudes: no se dibuja la distribución.")
        h = sv.filtrar(sv.datos_csv("eda_hist.csv"), filtros)
        h = h[h["variable"] == variable].groupby(["target", "bin"], as_index=False)["n"].sum()
        bordes = np.asarray(info["bordes"], float) * info["factor"]
        centros = (bordes[:-1] + bordes[1:]) / 2
        med = {}
        for t in (0, 1):
            n = h[h["target"] == t].set_index("bin")["n"].reindex(range(len(centros)), fill_value=0).to_numpy()
            med[t] = _mediana(n[np.argsort(centros)], np.sort(centros))
        d = info["decimales"]
        etq = info["etiqueta"]
        if abs(med[1] - med[0]) < (bordes.max() - bordes.min()) / 40:
            titulo = f"«{etq}» se reparte casi igual entre quienes pagan y quienes incumplen"
        else:
            sentido = "más bajo" if med[1] < med[0] else "más alto"
            titulo = (f"Quien incumple tiene un valor {sentido} de «{etq}»: mediana cercana a "
                      f"{med[1]:,.{d}f} frente a {med[0]:,.{d}f}")
        nota = (f"Distribución: porcentaje de cada grupo por tramo, {n_sel:,} solicitudes del desarrollo, entre los percentiles "
                "1 y 99 (los faltantes no entran). Fuente: dashboard_data/eda_hist.csv.")
        return plots.histograma_target(h, info, tema), titulo, nota
    except Exception as e:                      # noqa: BLE001
        return _vacia(tema, e)


def _categorias(filtros: dict, categoria: str, tasa_sel: float, tema: str) -> tuple:
    try:
        t = sv.filtrar(sv.datos_csv("eda_categorias.csv"), filtros)
        t = t[t["variable"] == categoria].groupby("nivel", as_index=False)[["n", "n_mora"]].sum()
        t = t[t["n"] >= MIN_NIVEL]
        if t.empty:
            return _vacia(tema, f"Ningún nivel reúne {MIN_NIVEL} solicitudes con estos filtros.")
        tasa = (100 * t["n_mora"] / t["n"]).to_numpy()
        alto, bajo = t.iloc[int(tasa.argmax())], t.iloc[int(tasa.argmin())]
        nombre = CATEGORIAS.get(categoria, categoria).lower()
        if len(t) == 1:
            titulo = f"{alto['nivel']}: {tasa.max():.1f} % de mora"
        else:
            titulo = (f"{alto['nivel']} tiene la mora más alta ({tasa.max():.1f} %) y "
                      f"{bajo['nivel']} la más baja ({tasa.min():.1f} %)")
        nota = (f"Relación con la mora: tasa por {nombre}, niveles con al menos {MIN_NIVEL} solicitudes. "
                "Fuente: dashboard_data/eda_categorias.csv.")
        return plots.tasa_mora_categorias(t, tasa_sel, tema), titulo, nota
    except Exception as e:                      # noqa: BLE001
        return _vacia(tema, e)


def _faltantes(filtros: dict, n_sel: int, hay_filtro: bool, tema: str) -> tuple:
    try:
        if sv.existe("eda_faltantes.csv") and n_sel > 0:
            f = sv.filtrar(sv.datos_csv("eda_faltantes.csv"), filtros).groupby("variable", as_index=False)["n_faltantes"].sum()
            f = f.assign(pct=100 * f["n_faltantes"] / n_sel)
            fuente = "dashboard_data/eda_faltantes.csv"
        else:
            f, fuente = sv.datos_csv("faltantes_global.csv"), "artifacts/metadata.json"
        k = int((f.sort_values("pct", ascending=False).head(12)["pct"] > 50).sum())
        titulo = (f"{k} de las 12 variables más vacías superan el 50 % de faltantes"
                  if k else "Ninguna de las 12 variables más vacías supera el 50 % en esta selección")
        nota = (f"Faltantes de la selección, en las 12 variables más vacías del desarrollo y las del histograma. Fuente: {fuente}."
                if fuente.startswith("dashboard") else
                "Porcentaje de valores faltantes en todo el desarrollo; no cambia con los filtros. Fuente: esquema_entrada de "
                "artifacts/metadata.json.")
        return plots.faltantes(f, tema, fuente), titulo, nota
    except Exception as e:                      # noqa: BLE001
        return _vacia(tema, e)


def _correlaciones(tema: str) -> tuple:
    try:
        corr = sv.datos_csv("eda_correlaciones.csv", True)
        etiquetas = {k: v["etiqueta"] for k, v in sv.datos_json("eda_bins.json").items()} | {"TARGET": "Mora"}
        rho = corr["TARGET"].drop("TARGET")
        fuerte = rho.abs().idxmax()
        titulo = (f"Relaciones débiles: ninguna de estas variables pasa de |ρ| = {rho.abs().max():.2f} con la mora; "
                  f"la más asociada es «{etiquetas.get(fuerte, fuerte)}»")
        nota = ("Relaciones entre variables: correlación de Spearman entre las variables numéricas principales y la mora, en todo "
                "el desarrollo; no cambia con los filtros. Fuente: dashboard_data/eda_correlaciones.csv.")
        return plots.correlaciones(corr, etiquetas, tema), titulo, nota
    except Exception as e:                      # noqa: BLE001
        return _vacia(tema, e)


def _tarjetas(n_sel, mora_sel, n_total, mora_total, activos: set, particion: str = "desarrollo") -> list:
    if n_sel is None:
        motivo = ("N/D: errores_subgrupo.csv solo tiene conteos de un filtro a la vez, no de cruces."
                  if len(activos) > 1 else "N/D: faltan los agregados de la exploración (requieren datos/).")
        return [ui.kpi("Solicitudes en la selección", "N/D", nota=motivo), ui.kpi("Tasa de mora", "N/D", nota=motivo)]
    tasa, tasa_total = 100 * mora_sel / max(n_sel, 1), 100 * mora_total / max(n_total, 1)
    fuente = " Fuente: errores_subgrupo.csv." if particion == "prueba" else ""
    relativo = tasa / tasa_total if tasa_total else None
    return [
        ui.kpi("Solicitudes en la selección", ui.contador(n_sel, vivo=True),
               nota=f"{th.pct(n_sel / max(n_total, 1), 0)} de las {n_total:,} {_de(particion)}.{fuente}"),
        ui.kpi("Tasa de mora", ui.contador(tasa, 2, " %", vivo=True), nota=f"{mora_sel:,} solicitudes con dificultades de pago."),
        ui.kpi("Frente al total", ui.contador(tasa - tasa_total, 2, " pp", vivo=True),
               nota=f"Puntos porcentuales sobre la mora total {_de(particion)} ({tasa_total:.2f} %)."),
        ui.kpi("Riesgo relativo", ui.contador(relativo, 2, "×", vivo=True) if relativo is not None else "N/D",
               nota="Veces la tasa de mora general."),
    ]


def _insight(n_sel, mora_sel, n_total, mora_total, particion: str = "desarrollo"):
    if n_sel is None:
        return html.P("N/D: no hay conteos para esta combinación de filtros.", className="nota-grande")
    if n_sel == n_total:
        return html.P([html.Strong(f"Sin filtros: {n_total:,} solicitudes {_de(particion)} y {th.pct(mora_total / n_total, 2)} de mora. "),
                       "Elija un filtro para ver en qué se aparta un subgrupo del total."], className="nota-grande")
    tasa, base = mora_sel / max(n_sel, 1), mora_total / max(n_total, 1)
    return html.P([html.Strong(f"{n_sel:,} solicitudes ({th.pct(n_sel / n_total, 1)} {_de(particion)}) con {th.pct(tasa, 2)} de mora"),
                   f", {abs(tasa - base) * 100:.2f} puntos {'por encima' if tasa > base else 'por debajo'} del total "
                   f"({th.pct(base, 2)}). Es {tasa / base:.2f} veces la tasa general." if base else ""], className="nota-grande")


@callback(Output("eda-imp-fig", "figure"), Output("eda-imp-titulo", "children"), Output("eda-imp-nota", "children"),
          Input("tema", "data"))
def dibujar_importancia(tema):
    tema = th.tema_valido(tema)
    try:
        sg = sv.datos_json("shap_global.json")
        v = sg["variables"]
        return (plots.importancia_variables(sg, 8, tema),
                f"«{v[0]['etiqueta']}» pesa más del doble que cualquier otra variable",
                "Las 8 variables visibles con mayor media de |SHAP| de XGBoost; son las que se describen abajo. "
                "Fuente: dashboard_data/shap_global.json.") if v[0]["media_abs"] > 2 * v[1]["media_abs"] else (
                plots.importancia_variables(sg, 8, tema), f"«{v[0]['etiqueta']}» es la variable más determinante",
                "Las 8 variables visibles con mayor media de |SHAP| de XGBoost. Fuente: dashboard_data/shap_global.json.")
    except Exception as e:                      # noqa: BLE001
        return _vacia(tema, e)


@callback(
    Output("eda-hist-fig", "figure"), Output("eda-hist-titulo", "children"), Output("eda-hist-nota", "children"),
    Output("eda-cat-fig", "figure"), Output("eda-cat-titulo", "children"), Output("eda-cat-nota", "children"),
    Output("eda-falt-fig", "figure"), Output("eda-falt-titulo", "children"), Output("eda-falt-nota", "children"),
    Output("eda-kpis", "children"), Output("eda-alerta", "children"), Output("eda-ins-seleccion", "children"),
    Input("eda-contrato", "value"), Input("eda-ingreso", "value"), Input("eda-edad", "value"), Input("eda-ext1", "value"),
    Input("eda-variable", "value"), Input("eda-categoria", "value"), Input("tema", "data"),
)
def actualizar(contrato, ingreso, edad, ext1, variable, categoria, tema):
    """Callback de los filtros: KPIs, distribucion, mora por categoria y faltantes."""
    tema = th.tema_valido(tema)
    filtros = {"contrato": contrato or "todos", "ingreso": ingreso or "todos", "edad": edad or "todos", "ext1": ext1 or "todos"}
    activos = {(sv.GRUPO_DE[d], str(v)) for d, v in filtros.items() if v != "todos"}
    alerta = None
    n_sel = mora_sel = n_total = mora_total = None
    particion = "desarrollo"
    if sv.existe("eda_celdas.csv"):
        try:
            celdas = sv.datos_csv("eda_celdas.csv")
            sel = sv.filtrar(celdas, filtros)
            n_sel, mora_sel = int(sel["n"].sum()), int(sel["n_mora"].sum())
            n_total, mora_total = int(celdas["n"].sum()), int(celdas["n_mora"].sum())
            if n_sel == 0:
                alerta = dbc.Alert("Ninguna solicitud cumple estos filtros a la vez. Quite alguno.", color="warning")
        except Exception as e:                  # noqa: BLE001
            alerta = dbc.Alert([html.Strong("No se pudieron leer los agregados de la exploración. "), str(e)], color="warning")
    else:
        particion = "prueba"
        try:
            n_sel, mora_sel, n_total, mora_total = _conteos_prueba(activos)
        except Exception as e:                  # noqa: BLE001
            alerta = dbc.Alert([html.Strong("No se pudo leer errores_subgrupo.csv. "), str(e)], color="warning")
        alerta = alerta or dbc.Alert([html.Strong("Exploración parcial (N/D). "),
                                      "Sin los datos de Home Credit solo hay conteos de la prueba, un filtro a la vez."], color="info")
    tasa_sel = (mora_sel / n_sel) if n_sel else 0.0
    return (*_distribucion(filtros, variable, n_sel or 0, tema), *_categorias(filtros, categoria, tasa_sel, tema),
            *_faltantes(filtros, n_sel or 0, bool(activos), tema),
            _tarjetas(n_sel, mora_sel, n_total, mora_total, activos, particion), alerta,
            _insight(n_sel, mora_sel, n_total, mora_total, particion))


@callback(Output("eda-corr-fig", "figure"), Output("eda-corr-titulo", "children"), Output("eda-corr-nota", "children"),
          Input("tema", "data"))
def dibujar_correlaciones(tema):
    return _correlaciones(th.tema_valido(tema))


@callback(
    Output("eda-contrato", "value"), Output("eda-ingreso", "value"), Output("eda-edad", "value"), Output("eda-ext1", "value"),
    Input("eda-quitar", "n_clicks"), prevent_initial_call=True,
)
def quitar_filtros(_):
    return "todos", "todos", "todos", "todos"
