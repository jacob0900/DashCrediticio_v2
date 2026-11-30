"""Pagina 3. Modelos: cual conviene operar y un simulador.

Version para empresarios (exposicion de 10 minutos), sin formulacion matematica:

* **Comparación**: AUC en la prueba frente a lo que cuesta mantener cada modelo
  (modelos entrenados que hay que vigilar, horas de reentrenamiento y computo al ano).
  Cifras de ``dashboard_data/costos_mantenimiento.csv`` (``scripts/preparar_costos.py``).
* **Simulador**: prediccion en vivo con los modelos del Entregable 3.
"""
from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
import pandas as pd
from dash import ALL, Input, Output, State, callback, dash_table, dcc, html
from dash.dash_table.Format import Format, Scheme

from src import plots
from src import servicio as sv
from src import theme as th
from src import ui

dash.register_page(__name__, path="/modelos", name="Modelos & Predicción", title="Modelos | Riesgo de incumplimiento")

CONFORME = {
    "riesgo alto": "con 90 % de confianza, el conjunto de predicción solo contiene «incumple».",
    "riesgo bajo": "con 90 % de confianza, el conjunto de predicción solo contiene «paga».",
    "incierto": "el conjunto de predicción contiene las dos clases; el modelo no puede descartar ninguna.",
    "sin etiqueta": "el conjunto de predicción quedó vacío.",
}
PESTANAS = (("comparacion", "1. ¿Qué modelo conviene?"), ("vivo", "2. Simulador"))


def layout(**_):
    return html.Div(className="pagina", children=[
        html.Div(className="pagina-cabeza", children=[
            html.H1("¿Qué modelo conviene operar?"),
            html.P("Precisión frente a lo que cuesta mantener cada modelo, y un simulador para probar una solicitud."),
        ]),
        dbc.Tabs(id="mod-tabs", active_tab="comparacion",
                 children=[dbc.Tab(label=t, tab_id=k) for k, t in PESTANAS]),
        html.Div(id="mod-contenido"),
    ])


@callback(Output("mod-contenido", "children"), Input("mod-tabs", "active_tab"))
def abrir_pestana(pestana):
    constructor = {"comparacion": pestana_comparacion, "vivo": pestana_vivo}.get(pestana, pestana_comparacion)
    return ui.seguro(constructor, "esta pestaña")


# =============================================================================
# Pestana 1. Comparacion: precision frente a costo de mantenimiento
# =============================================================================
def _costos() -> pd.DataFrame:
    t = sv.datos_csv("costos_mantenimiento.csv").copy()
    t["tiempo_estimado"] = t["tiempo_estimado"].astype(str).str.lower().eq("true")
    return t.set_index("modelo")


def _duracion(h: float) -> str:
    if h >= 1:
        return f"{h:.1f} h"
    m = h * 60
    return f"{m:.0f} min" if m >= 1 else f"{m * 60:.0f} s"


def _miles(x: float, d: int = 0) -> str:
    """Formato colombiano: punto de miles y coma decimal."""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _cop(x: float) -> str:
    return "$" + _miles(x)


def _estilo_tabla() -> dict:
    return dict(
        sort_action="native", style_as_list_view=True,
        style_table={"overflowX": "auto", "border": "1px solid var(--linea)", "borderRadius": "6px"},
        style_header={"backgroundColor": "var(--superficie)", "color": "var(--tinta-2)", "fontWeight": "640", "fontSize": "13px",
                      "border": "0", "borderBottom": "2px solid var(--tinta)", "whiteSpace": "normal", "height": "auto",
                      "padding": "10px 12px", "fontFamily": "var(--fuente)", "textAlign": "left"},
        style_cell={"backgroundColor": "var(--superficie)", "color": "var(--tinta-2)", "fontFamily": "var(--fuente)",
                    "fontSize": "14px", "padding": "9px 12px", "border": "0", "borderBottom": "1px solid var(--linea)",
                    "fontVariantNumeric": "tabular-nums", "textAlign": "left", "minWidth": "84px",
                    "whiteSpace": "normal", "height": "auto"},
    )


def _tabla_costos():
    t = _costos()
    filas = []
    for k, f in t.iterrows():
        piezas = int(f["piezas"])
        filas.append({
            "modelo": k, "nombre": f["nombre"],
            "auc_prueba": round(float(f["auc_prueba"]), 4),
            "vs_xgboost": "—" if k == "xgboost" else f"{f['vs_xgboost']:+.4f}",
            "piezas": piezas,
            "piezas_txt": (f"{piezas} ({int(f['algoritmos']) - 1} algoritmos × 3 copias + combinador)" if piezas > 1 else "1"),
            "horas": round(float(f["horas_reentreno"]), 4),
            "horas_txt": _duracion(f["horas_reentreno"]) + (" *" if f["tiempo_estimado"] else ""),
            "veces_txt": ("—" if k == "xgboost" else f"{f['veces_xgboost']:.1f}×" if f["veces_xgboost"] >= 0.1
                          else f"{f['veces_xgboost']:.3f}×"),
            "cop_ano": round(float(f["cop_ano"])),
            "cop_txt": _cop(f["cop_ano"]),
        })
    columnas = [
        {"name": "Modelo", "id": "nombre"},
        {"name": "AUC en la prueba", "id": "auc_prueba", "type": "numeric", "format": Format(precision=4, scheme=Scheme.fixed)},
        {"name": "Frente a XGBoost (AUC)", "id": "vs_xgboost"},
        {"name": "Modelos entrenados que hay que mantener", "id": "piezas_txt"},
        {"name": "Reentrenar con las 246 mil solicitudes", "id": "horas_txt"},
        {"name": "Tiempo frente a XGBoost", "id": "veces_txt"},
        {"name": "Cómputo en la nube al año (COP)", "id": "cop_txt"},
    ]
    condicional = [{"if": {"row_index": "odd"}, "backgroundColor": "var(--superficie-2)"},
                   {"if": {"filter_query": '{modelo} = "xgboost"'}, "backgroundColor": "var(--foco-suave)", "color": "var(--tinta)"},
                   {"if": {"filter_query": '{modelo} = "xgboost"', "column_id": "nombre"}, "fontWeight": "800",
                    "borderLeft": "4px solid var(--foco)"},
                   {"if": {"filter_query": "{piezas} > 1", "column_id": "piezas_txt"}, "color": "var(--critico)",
                    "fontWeight": "700"}]
    estilo = _estilo_tabla()
    return dash_table.DataTable(
        id="mod-tabla-costos", data=filas, columns=columnas, style_data_conditional=condicional,
        style_cell_conditional=[{"if": {"column_id": "nombre"}, "minWidth": "200px", "color": "var(--tinta)"},
                                {"if": {"column_id": "piezas_txt"}, "minWidth": "220px"}],
        **estilo)


def pestana_comparacion():
    t = _costos()
    sup = sv.datos_json("costos_supuestos.json")
    x, s = t.loc["xgboost"], t.loc["elar"]
    kpis = html.Div(className="kpis", children=[
        ui.kpi("XGBoost, AUC en la prueba", f"{x['auc_prueba']:.4f}", destacado=True,
               nota=f"1 modelo. Se reentrena en {_duracion(x['horas_reentreno'])} con las {_miles(sup['n_filas'])} solicitudes."),
        ui.kpi("Lo que el stacking le gana a XGBoost", f"{s['vs_xgboost']:+.4f}",
               nota=f"A cambio de {int(s['piezas'])} modelos que vigilar y unas {s['veces_xgboost']:.0f} veces más tiempo de "
                    "reentrenamiento."),
        ui.kpi("Cómputo al año del stacking", _cop(s["cop_ano"]),
               nota=f"Frente a {_cop(x['cop_ano'])} de XGBoost. El cómputo es barato para todos: el costo real está en las "
                    "piezas que hay que mantener."),
    ])
    return html.Div(className="pestana", children=[
        html.H2("Precisión frente a costo de mantenimiento", className="seccion-titulo"),
        html.P(["El AUC mide qué tan bien ordena el modelo a los clientes de menor a mayor riesgo (1 = perfecto, 0.5 = al azar). "
                "El stacking combina 24 algoritmos distintos y queda primero, pero solo por ",
                html.B(f"{s['vs_xgboost']:+.4f}"), " de AUC. Para operarlo hay que reentrenar, versionar y vigilar ",
                html.B(f"{int(s['piezas'])} modelos"), "; con XGBoost, ", html.B("uno"), "."], className="nota-grande"),
        kpis,
        ui.seguro(_tabla_costos, "la tabla de comparación"),
        html.P([
            "Cómo se calculó. AUC: protocolo del modelo #2 (787 variables, prueba de 61 502 solicitudes), ",
            html.Code("entrega_modelo2/tabla_lideres.csv"), "; el stacking lineal es el mismo stacking sin la ponderación por "
            "desacuerdo (ablación A2). Tiempos: un reentrenamiento con hiperparámetros fijos sobre las ",
            _miles(sup["n_filas"]), " solicitudes de desarrollo, medido en el equipo del proyecto. ",
            html.B("* Estimado: "), "Home Credit no tiene medido el tiempo del stacking; se tomó el de random forest en Home Credit "
            f"por el cociente stacking / random forest medido en Taiwan default ({sup['cociente_stacking_rf_taiwan']:.0f} veces, "
            f"{_miles(sup['n_taiwan'])} filas). Cómputo: {sup['reentrenos_ano']} reentrenamientos al año en una {sup['maquina']} "
            f"a {sup['usd_hora']:.4f} USD/h, con TRM de {_miles(sup['trm'], 2)} COP por dólar ({sup['fecha_trm']}). ".replace("0.8064", "0,8064"),
            "Fuente: dashboard_data/costos_mantenimiento.csv (scripts/preparar_costos.py)."], className="nota"),
    ])


# =============================================================================
# Pestana 2. Simulador
# =============================================================================
def _campo(c: dict) -> html.Div:
    idc = {"type": "mod-campo", "columna": c["columna"]}
    if c["tipo"] == "categorica":
        control = dbc.Select(id=idc, options=[{"label": n, "value": n} for n in c["niveles"]], value=c["defecto"])
        ayuda, rotulo = c["ayuda"], c["etiqueta"]
    else:
        lo, hi = sv.rango_visible(c)
        d = c["decimales"]
        control = dbc.Input(id=idc, type="number", min=lo, max=hi, step=10 ** -d if d else 1, value=sv.valor_visible(c))
        ayuda = f"{c['ayuda']} Entre {lo:,.{d}f} y {hi:,.{d}f}."
        rotulo = c["etiqueta"] + (f" ({c['unidad']})" if c.get("unidad") else "")
    return html.Div(className="campo", children=[dbc.Label(rotulo), control, html.Div(ayuda, className="campo-ayuda")])


def pestana_vivo():
    meta, form = sv.metadatos(), sv.formulario()
    opciones = [{"label": f"{th.nombre_modelo(m)} (AUC en la prueba {meta[m]['auc_prueba_artefacto']:.4f})", "value": m}
                for m in sv.VIVOS if m in meta]
    provisional = None if form.get("definitivo") else dbc.Alert(
        "Lista provisional de variables (ganancia de XGBoost y rangos aproximados).", color="warning")
    formulario = html.Section(className="panel formulario", children=[
        html.H3("La solicitud"),
        html.P(f"Edite las {len(form['campos'])} variables que más pesan en XGBoost ({form['criterio']}) y pulse «Calcular "
               "riesgo». Las demás columnas quedan en el perfil base: la mediana o la moda del desarrollo.", className="nota"),
        provisional,
        html.Div([dbc.Label("Modelo", html_for="mod-modelo"), dbc.Select(id="mod-modelo", options=opciones, value="xgboost"),
                  html.Div("KNN no está disponible en vivo: pesa unos 40 MB y necesita FAISS. El stacking tampoco: necesita sus "
                           "73 modelos internos (ver la pestaña Comparación).", className="campo-ayuda")]),
        html.Div([_campo(c) for c in form["campos"]], className="campos"),
        html.Div(className="acciones", children=[
            dbc.Button("Calcular riesgo", id="mod-calcular", color="primary", n_clicks=0),
            dbc.Button("Volver al perfil base", id="mod-restablecer", color="secondary", outline=True, n_clicks=0)]),
        html.P("La edad es una variable sensible: se incluye porque está entre las que más pesan, y un uso real exigiría "
               "revisión de equidad. El sexo no se muestra ni se puede editar.", className="nota"),
    ])
    resultado = html.Div(className="resultado", children=[
        # contenedor vacio y decorativo: assets/motion.js dibuja la tarjeta y le da el color de la decision
        html.Div(className="tarjeta-escena", **{"data-tarjeta": "simulador", "aria-hidden": "true"}),
        dcc.Loading(html.Section(id="mod-resultado", className="panel", **{"aria-live": "polite"}), type="dot",
                    color="var(--foco)", delay_show=350, overlay_style={"visibility": "visible", "opacity": 0.45}),
        ui.panel("mod-shap"),
    ])
    hijos = [html.Div([formulario, resultado], className="vivo")]
    return html.Div(className="pestana", children=hijos)


def _medidor(p: float, umbral: float | None, zona: tuple | None, sobre: bool) -> html.Div:
    """Medidor lineal de la probabilidad calibrada, con la marca del umbral de coste
    y la franja donde la prediccion conforme queda incierta."""
    tope = 0.6 if max(p, umbral or 0, (zona or (0, 0))[1]) <= 0.55 else 1.0
    pos = lambda v: f"{100 * min(max(v / tope, 0), 1):.2f}%"          # noqa: E731
    pista = []
    if zona and zona[1] > zona[0]:
        pista.append(html.Div(className="medidor-banda", style={"left": pos(zona[0]), "width": f"{100 * (min(zona[1], tope) - zona[0]) / tope:.2f}%"}))
    pista.append(html.Div(className="medidor-relleno" + (" sobre" if sobre else ""), style={"--ancho": pos(p)}))
    if umbral is not None:
        pista.append(html.Div(html.Span(f"Umbral {th.pct(umbral, 1)}"), className="medidor-umbral", style={"left": pos(umbral)}))
    return html.Div(className="medidor", role="img", **{"aria-label": f"Probabilidad calibrada {th.pct(p, 1)}"}, children=[
        html.Div(pista, className="medidor-pista"),
        html.Div([html.Span("0 %"), html.Span(f"{th.pct(tope / 2, 0)}"), html.Span(f"{th.pct(tope, 0)}")], className="medidor-escala"),
        html.Div(className="leyenda-linea", children=[
            html.Span([html.I(className="l-umbral"), "Umbral de coste, en escala calibrada"]),
            html.Span([html.I(className="l-banda"), "Franja incierta de la predicción conforme"]) if zona else None]),
    ])


def _resultado(r: dict) -> list:
    meta = sv.metadatos()[r["modelo"]]
    nombre = th.nombre_modelo(r["modelo"])
    sobre = bool(r["decision"])
    avisos = []
    if r["calibrada"] is None:
        avisos.append(dbc.Alert(f"Probabilidad calibrada de {nombre}: N/D (falta su calibrador). Se muestra el puntaje sin "
                                "calibrar, que no debe leerse como probabilidad.", color="warning"))
    p = r["calibrada"]
    cabeza = html.Div(className="resultado-cabeza", children=[
        html.Div([html.Div("Probabilidad calibrada (isotónica) de incumplir" if p is not None else "Puntaje del modelo, sin calibrar",
                           className="kpi-rotulo"),
                  html.Div(f"{th.pct(p, 1)}" if p is not None else f"{r['puntaje']:.4f}", className="prob-valor")]),
        ui.sello("Sobre el umbral de coste" if sobre else "Bajo el umbral de coste",
                 "sello-entrada " + ("sello-critico" if sobre else "sello-bien"), icono="!" if sobre else "✓"),
    ])
    cuerpo = [cabeza]
    if p is not None:
        cuerpo.append(_medidor(p, r["umbral_calibrado"], r["zona_incierta"], sobre))
        cuerpo.append(html.P(className="conforme", children=[
            "Etiqueta conforme: ", html.B(r["conformal"]), ". Es decir, " + CONFORME.get(r["conformal"], "")]))
    cuerpo.append(html.P(className="conforme", children=[
        f"El puntaje de {nombre} ({r['puntaje']:.4f}) ", html.B("alcanza" if sobre else "no alcanza"),
        f" su umbral de coste ({r['umbral']:.4f}), elegido para que un incumplimiento no detectado pese "
        f"{sv.resumen().get('coste_fn', 10)} rechazos de buenos clientes. El modelo ordena y explica; la decisión exige revisión humana."]))
    cuerpo.append(html.P(className="nota", children=[
        f"Modelo: ganador del Entregable 3 con {sv.resumen().get('n_columnas_e3', 483)} entradas "
        f"(AUC en la prueba {meta['auc_prueba_artefacto']:.4f}, artifacts/metadata.json). ",
        f"Calibrador: {r['calibrador']['fuente']}." if r.get("calibrador") else ""]))
    return avisos + cuerpo


@callback(
    Output("mod-resultado", "children"),
    Output("mod-shap-fig", "figure"), Output("mod-shap-titulo", "children"), Output("mod-shap-nota", "children"),
    Input("mod-calcular", "n_clicks"), Input("mod-modelo", "value"), Input("tema", "data"),
    State({"type": "mod-campo", "columna": ALL}, "value"), State({"type": "mod-campo", "columna": ALL}, "id"))
def predecir(_, modelo, tema, valores, ids):
    """Formulario -> probabilidad calibrada, decision, etiqueta conforme y SHAP local, al pulsar «Calcular riesgo»."""
    tema = th.tema_valido(tema)
    vacia = plots.figura_vacia(tema, "Corrija las entradas para ver la explicación.")
    try:
        entradas = {i["columna"]: v for i, v in zip(ids, valores)}
        errores = sv.validar(entradas)
        if errores:
            alerta = dbc.Alert([html.Strong("Hay entradas fuera de rango o vacías."), html.Ul([html.Li(e) for e in errores])], color="danger")
            return alerta, vacia, "Sin predicción", "Corrija las entradas marcadas."
        r = sv.predecir(modelo, entradas)
        sh = r["shap"]
        if sh is None:
            fig = plots.figura_vacia(tema, f"{th.nombre_modelo(modelo)} no tiene una descomposición SHAP exacta en vivo.")
            return (_resultado(r), fig, f"Sin explicación local para {th.nombre_modelo(modelo)}",
                    "Las explicaciones exactas existen para XGBoost, random forest, árbol y regresión logística.")
        mayor = max(sh["items"][:-1], key=lambda t: abs(t[1]))
        titulo = f"«{mayor[0]}» es lo que más {'sube' if mayor[1] > 0 else 'baja'} el riesgo de esta solicitud"
        nota = (f"Contribución de cada variable del formulario en escala {sh['escala']}: naranja sube el riesgo y azul lo baja. "
                f"La probabilidad de arriba es la calibrada, no esta escala. Método: {sh['metodo']}.")
        return _resultado(r), plots.cascada_shap(sh["items"], sh["base"], sh["escala"], tema), titulo, nota
    except Exception as e:                      # noqa: BLE001
        return ui.alerta_error(e, "la predicción"), plots.figura_vacia(tema, "No hay predicción que explicar."), "Sin predicción", str(e)


@callback(Output({"type": "mod-campo", "columna": ALL}, "value"),
          Input("mod-restablecer", "n_clicks"), State({"type": "mod-campo", "columna": ALL}, "id"), prevent_initial_call=True)
def restablecer(_, ids):
    campos = {c["columna"]: c for c in sv.formulario()["campos"]}
    return [campos[i["columna"]]["defecto"] if campos[i["columna"]]["tipo"] == "categorica" else sv.valor_visible(campos[i["columna"]])
            for i in ids]
