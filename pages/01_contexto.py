"""Pagina 1. Contexto (version para empresarios).

Cinco escenas que aparecen con el scroll: el problema, los datos y la tarea, la
formulacion, el proceso y el resultado con las conclusiones. El modelo
recomendado es XGBoost: el stacking de 24 algoritmos gana por poco y cuesta 73
modelos de mantenimiento (pagina Modelos, pestana Comparacion).

Cada cifra sale de un archivo: ``dashboard_data/resumen.json`` y
``entrega_modelo2/`` (``scripts/preparar_modelo2.py``, desde los resultados del modelo #2).
"""
from __future__ import annotations

import json

import dash
from dash import dcc, html

from src import plots
from src import servicio as sv
from src import theme as th
from src import ui
from src import config          # despues de servicio: N_EXTERNOS y N_INTERNOS del protocolo

dash.register_page(__name__, path="/", name="Contexto", title="Contexto | Riesgo de incumplimiento")

ESCENAS = ["El problema", "Datos y tarea", "Formulación", "El proceso", "Resultado y conclusiones"]
BOOSTING = ("xgboost", "xgb500", "catboost", "lightgbm")
PRUEBAS = (("delong_oof", "DeLong fuera de muestra"), ("delong_test", "DeLong en la prueba"),
           ("nadeau_bengio", "t corregida de Nadeau–Bengio"), ("wilcoxon", "Wilcoxon pareado"))


def _escena(k: int, hijos: list, clase: str = "") -> html.Section:
    return html.Section(id=f"escena-{k}", className=f"escena {clase}".strip(),
                        **{"aria-label": f"Escena {k}: {ESCENAS[k - 1]}"}, children=hijos)


def _tarjeta(momento: str, tono: str | None = None) -> html.Div:
    """Contenedor vacio y decorativo de la tarjeta protagonista; assets/motion.js la dibuja."""
    extra = {"data-tono": tono} if tono else {}
    return html.Div(className="tarjeta-escena", **{"data-tarjeta": momento, "aria-hidden": "true"}, **extra)


def _particion() -> dict:
    """Particion de la comparacion del modelo original (entrega_modelo2/resumen_modelo2.json)."""
    return sv.modelo2()["particion"]


def _miles(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def _paso(k: int) -> html.P:
    return html.P(f"Escena {k} de {len(ESCENAS)}. {ESCENAS[k - 1]}", className="escena-paso")


# ---------------------------------------------------------------------------
def gancho(r: dict) -> html.Section:
    n, prev, coste = r["n_total"], r["prevalencia"], r.get("coste_fn", 10)
    # posiciones decorativas del pictograma; solo su cantidad es un dato (la prevalencia)
    marcadas = [7, 23, 31, 46, 58, 64, 79, 92, 15, 88, 39, 71][:max(1, round(100 * prev))]
    orden = {pos: i for i, pos in enumerate(sorted(marcadas))}
    fichas = [html.Span(className="ficha mora" if i in orden else "ficha", style={"--i": orden.get(i, 0)})
              for i in range(100)]
    texto = html.Div(className="gancho-texto", children=[
        _paso(1),
        html.H1(className="gancho-titulo", children=[
            ui.contador(n, clase="cifra-heroe"),
            html.Span("solicitudes de crédito, y hay que decidir sobre cada una", className="heroe-sufijo")]),
        html.P([f"De cada 100, {len(marcadas)} terminan con dificultades de pago: una prevalencia de {th.pct(prev, 2)}. "
                "Home Credit presta a personas con poco o ningún historial bancario, así que el riesgo hay que estimarlo con "
                "la solicitud y con el rastro que la persona dejó en otras entidades."], className="prosa"),
        html.P(["Equivocarse no cuesta lo mismo en los dos sentidos: dejar pasar a una persona que no va a pagar "
                f"cuesta lo que rechazar a {coste} buenos clientes."], className="prosa"),
        html.P("Fuente: tamaño y prevalencia de dashboard_data/resumen.json y artifacts/metadata.json. La razón de costes "
               "es un supuesto del negocio (MODEL_CARD.md).", className="nota"),
    ])
    figura = html.Div(className="gancho-figura", children=[
        _tarjeta("hero"),
        html.Div(fichas, className="fichas", role="img",
                 **{"aria-label": f"Cien solicitudes; {len(marcadas)} de ellas, en naranja, terminan en mora."}),
        html.Div(className="balanza", children=[
            html.Div(className="balanza-lado", children=[
                html.Div([html.Span(className="ficha mora")], className="balanza-fichas"),
                html.Span("1 incumplimiento que no se detecta", className="balanza-rotulo")]),
            html.Span("=", className="balanza-igual", **{"aria-label": "cuesta lo mismo que"}),
            html.Div(className="balanza-lado", children=[
                html.Div([html.Span(className="ficha") for _ in range(coste)], className="balanza-fichas"),
                html.Span(f"{coste} buenos clientes rechazados", className="balanza-rotulo")]),
        ]),
    ])
    return _escena(1, [texto, figura], "escena-dos")


def datos_tarea(r: dict) -> html.Section:
    entradas = _particion()["variables"]
    desc = sv.datos_json("eda_descriptivos.json")["estructura"] if sv.existe("eda_descriptivos.json") else {}
    definiciones = [
        ("Variable objetivo (y)", f"TARGET = 1 si el cliente tuvo dificultades de pago, 0 si no. Prevalencia {th.pct(r['prevalencia'], 2)}."),
        ("Variables predictoras (X)", (f"{r['n_columnas_e3']} entradas por solicitud" +
                                       (f" ({desc['n_cuantitativas']} cuantitativas y {desc['n_cualitativas']} cualitativas)" if desc else "") +
                                       ": datos de la solicitud y agregados de buró, créditos previos, cuotas y saldos. "
                                       f"La comparación final de modelos usa {entradas} variables construidas con las mismas tablas.")),
        ("Tipo de tarea", "Aprendizaje supervisado: clasificación binaria probabilística, con clases desbalanceadas y una "
                          "decisión sensible al coste."),
    ]
    objetivos = [
        "Ordenar a los solicitantes por riesgo (AUC).",
        "Estimar una probabilidad de incumplimiento confiable (calibrada).",
        "Decidir con un umbral que minimice el coste 10:1.",
        "Explicar cada decisión, variable por variable.",
        "Elegir, entre 10 modelos, el que mejor equilibra precisión y costo de operación.",
    ]
    texto = html.Div(className="escena-cabeza", children=[
        _paso(2),
        html.H2("Qué se predice, con qué y para qué"),
        html.Dl(className="definiciones", children=[html.Div([html.Dt(a), html.Dd(b)]) for a, b in definiciones]),
        html.Div(className="cifras-linea", children=[
            html.Div([html.B(f"{r['n_desarrollo']:,}"), html.Span("para desarrollar los modelos")], className="cifra-linea"),
            html.Div([html.B(f"{r['n_prueba']:,}"), html.Span("de prueba, abiertas una sola vez")], className="cifra-linea")]),
    ])
    aparte = html.Aside(className="aparte aparte-foco", children=[
        _tarjeta("tablas"),
        html.H3("Objetivos"),
        html.Ol([html.Li(o) for o in objetivos], className="lista"),
        html.P("Fuentes: DATA_STATEMENT.md y MODEL_CARD.md.", className="nota"),
    ])
    return _escena(2, [texto, aparte], "escena-dos")


def formulacion() -> html.Section:
    return _escena(3, [
        html.Div(className="escena-cabeza", children=[
            _paso(3),
            html.H2("El problema en una ecuación"),
            html.P("Se aprende una función que estima la probabilidad de incumplir, se entrena con una pérdida logística "
                   "penalizada y se decide con el umbral que minimiza el coste esperado.", className="prosa"),
        ]),
        html.Div(className="formulas", children=[
            html.Div(className="formula-tarjeta", children=[
                html.Span("1. Qué se estima", className="formula-rotulo"),
                ui.texto_md("La probabilidad de incumplir de cada solicitud:"),
                ui.ecuacion(r"\hat\pi(\mathbf x)=\Pr(Y=1\mid \mathbf X=\mathbf x)"),
                ui.texto_md("a partir de los datos etiquetados"),
                ui.ecuacion(r"\mathcal D=\{(\mathbf x_i,\,y_i)\}_{i=1}^{n},\qquad y_i\in\{0,1\}"),
            ]),
            html.Div(className="formula-tarjeta", children=[
                html.Span("2. Con qué pérdida", className="formula-rotulo"),
                ui.texto_md("Log-loss sobre el logit $\\eta_i=\\mathbf d(\\mathbf x_i)^{\\top}\\theta$, con penalización cuadrática:"),
                ui.ecuacion(r"\min_{\theta}\ \sum_{i=1}^{n}\Big[\log\big(1+e^{\eta_i}\big)-y_i\,\eta_i\Big]+\tfrac12\,\theta^{\top}\Lambda\,\theta"),
                ui.texto_md("con $\\Lambda$ diagonal y positiva: la pérdida es estrictamente convexa y tiene un único mínimo."),
                ui.ecuacion(r"\Lambda=\mathrm{diag}\big(\lambda_b,\ \lambda_w\mathbf 1_M,\ \lambda_\Gamma\mathbf 1_{3M},\ \lambda_c\mathbf 1_3\big)"),
            ]),
            html.Div(className="formula-tarjeta", children=[
                html.Span("3. Cómo se decide", className="formula-rotulo"),
                ui.texto_md("Se rechaza si la probabilidad alcanza el umbral:"),
                ui.ecuacion(r"\delta(\mathbf x)=\mathbf 1\big[\hat\pi(\mathbf x)\ge u^\ast\big]"),
                ui.texto_md("y el umbral minimiza el coste, con un falso negativo que pesa 10 falsos positivos:"),
                ui.ecuacion(r"u^\ast=\arg\min_{u}\ 10\,\mathrm{FN}(u)+\mathrm{FP}(u)"),
            ]),
            html.Div(className="formula-tarjeta", children=[
                html.Span("4. Cómo se evalúa", className="formula-rotulo"),
                ui.texto_md("Métrica principal: la probabilidad de ordenar bien a un par incumple / paga:"),
                ui.ecuacion(r"\mathrm{AUC}=\Pr\big(\hat\pi(\mathbf x^{+})>\hat\pi(\mathbf x^{-})\big)"),
                ui.texto_md("y además el coste de la decisión y el error de calibración (ECE)."),
            ]),
        ]),
        html.P(f"θ son los parámetros del {sv.nombre_original(prosa=True)}: el intercepto, los pesos de sus 24 modelos miembro y su "
               "modulación por el desacuerdo (pestaña Fundamentos de la página Modelos). Fuente: TEORIA.md y MODEL_CARD.md del "
               "modelo original.", className="nota"),
    ])


def proceso(r: dict, n_modelos: int) -> html.Section:
    part = _particion()
    pasos = [
        {"titulo": "Datos", "detalle": f"{r['n_total']:,} solicitudes"},
        {"titulo": "EDA y entradas", "detalle": f"{part['variables']} variables"},
        {"titulo": "Validación", "detalle": f"{part['pliegues']} × {part['repeticiones']} pliegues"},
        {"titulo": "Modelos", "detalle": f"{n_modelos} comparados"},
        {"titulo": "Calibración", "detalle": "isotónica"},
        {"titulo": "Conformal", "detalle": "cobertura del 90 %"},
        {"titulo": "Dashboard", "detalle": "decisión explicada"},
    ]
    return _escena(4, [
        html.Div(className="escena-cabeza", children=[
            _paso(4),
            html.H2(f"De la solicitud a la decisión en {len(pasos)} pasos"),
            html.P("Cada paso deja un resultado que el siguiente usa. La prueba no participa en ninguna decisión: se abre una sola "
                   "vez, al final. El detalle de cada paso está en las páginas Exploración y Modelos.", className="prosa"),
        ]),
        html.Div(className="pipeline", **{"data-pasos": json.dumps(pasos, ensure_ascii=False)}),
        html.Ol([html.Li(f"{p['titulo']}: {p['detalle']}") for p in pasos], className="solo-lectores"),
    ])


def resultado(lideres, r: dict) -> html.Section:
    m2 = sv.modelo2()
    part, fx, rec = m2["particion"], m2["frente_a_xgboost"], m2["recall_top10"]
    t = lideres.set_index("modelo")
    costos = sv.datos_csv("costos_mantenimiento.csv").set_index("modelo")
    clasico = t.drop(index=[m for m in t.index if m in BOOSTING or th.es_elar(m)])["auc_prueba"].idxmax()
    pruebas = [(n, fx["pruebas"][k]["p_holm"]) for k, n in PRUEBAS]
    n_sig = sum(p < 0.05 for _, p in pruebas)
    extra = (rec["elar"] - rec["xgboost"]) * r["prevalencia"] * 10_000      # morosos adicionales por 10 000 solicitudes
    piezas = int(costos.loc["elar", "piezas"])
    tarjetas = html.Div(className="kpis kpis-grandes", children=[
        ui.kpi("XGBoost (recomendado), AUC en la prueba", f"{t.loc['xgboost', 'auc_prueba']:.4f}", destacado=True,
               pildora="1 modelo",
               nota=f"Revisando solo el 10 % más riesgoso de las solicitudes detecta el {th.pct(rec['xgboost'], 1)} de los morosos."),
        ui.kpi("Stacking de 24 algoritmos, AUC en la prueba", f"{t.loc['elar', 'auc_prueba']:.4f}",
               pildora=f"{fx['dif_prueba']:+.4f} frente a XGBoost",
               nota=f"Gana por poco y exige mantener {piezas} modelos."),
        ui.kpi(f"{th.nombre_modelo(clasico)} (línea base), AUC en la prueba", f"{t.loc[clasico, 'auc_prueba']:.4f}",
               nota=f"El mejor modelo clásico. XGBoost lo supera por "
                    f"{t.loc['xgboost', 'auc_prueba'] - t.loc[clasico, 'auc_prueba']:+.4f}."),
    ])
    return _escena(5, [
        html.Div(className="escena-cabeza", children=[
            _paso(5),
            html.H2(f"XGBoost llega a {t.loc['xgboost', 'auc_prueba']:.3f} de AUC con un solo modelo."),
        ]),
        tarjetas,
        html.Div(className="veredicto", children=[
            _tarjeta("veredicto", tono="bien"),
            ui.sello("Recomendado: XGBoost", "sello-escena"),
            html.P([f"El stacking de 24 algoritmos le gana a XGBoost por {fx['dif_prueba']:+.4f} de AUC, y {n_sig} de 4 pruebas "
                    "estadísticas confirman que la diferencia es real. En el negocio es pequeña: ",
                    html.B(f"unos {extra:.0f} morosos más detectados por cada 10.000 solicitudes"),
                    f" (revisando el 10 % más riesgoso), a cambio de mantener {piezas} modelos en lugar de uno. ",
                    f"Todos se evaluaron con las mismas {part['variables']} variables y la misma prueba de "
                    f"{_miles(part['n_prueba'])} solicitudes. ",
                    dcc.Link("Ver la comparación con costos", href="/modelos"), "."], className="prosa"),
        ]),
        ui.seguro(lambda: conclusiones(lideres, r), "las conclusiones"),
    ])


def conclusiones(lideres, r: dict) -> html.Div:
    """Conclusiones para el negocio, con las cifras leidas de entrega_modelo2/ y dashboard_data/."""
    m2 = sv.modelo2()
    rec = m2["recall_top10"]
    t = lideres.set_index("modelo")
    costos = sv.datos_csv("costos_mantenimiento.csv").set_index("modelo")
    err = sv.tabla("errores_subgrupo.csv")
    dist = sv.tabla("distribucion.csv").set_index("modelo")
    etq = err["grupo"].map(th.GRUPOS).fillna(err["grupo"]) + ": " + err["nivel"].astype(str)
    bajos = err.nsmallest(3, "auc_elar")
    x, s = costos.loc["xgboost"], costos.loc["elar"]
    items = [
        ("XGBoost es la opción para operar", f"AUC {t.loc['xgboost', 'auc_prueba']:.4f} en la prueba, segundo de "
                                             f"{len(t)} modelos, con un solo modelo que se reentrena en "
                                             f"{x['horas_reentreno'] * 60:.0f} minutos."),
        ("Más complejidad casi no paga", f"El stacking gana {s['vs_xgboost']:+.4f} de AUC pero son {int(s['piezas'])} modelos "
                                         f"y unas {s['veces_xgboost']:.0f} veces más tiempo de reentrenamiento."),
        ("Encuentra 4 de cada 10 morosos en el 10 % más riesgoso", f"Con XGBoost, el 10 % de solicitudes con mayor riesgo contiene "
                                                                   f"el {th.pct(rec['xgboost'], 1)} de los morosos; al azar "
                                                                   "sería el 10 %."),
        ("Se sostiene con datos nuevos", f"XGBoost pasa de {dist.loc['xgboost', 'auc_externo_media']:.4f} en la validación a "
                                         f"{dist.loc['xgboost', 'auc_prueba']:.4f} en la prueba, que no se tocó durante el desarrollo."),
        ("Segmentos más difíciles", "; ".join(f"{etq[i]} ({f['auc_elar']:.2f})" for i, f in bajos.iterrows()) +
                                    ". Ahí conviene revisión manual."),
    ]
    return html.Div(className="conclusiones", children=[
        html.H3("Conclusiones"),
        html.Div(className="limites", children=[html.Div([html.H4(a), html.P(b)], className="limite") for a, b in items]),
        html.P("Fuentes: entrega_modelo2/ (tabla_lideres.csv, resumen_modelo2.json, distribucion.csv y errores_subgrupo.csv) "
               "y dashboard_data/costos_mantenimiento.csv. Los AUC por segmento son del stacking.", className="nota"),
    ])


def layout(**_):
    r = sv.resumen()
    if not r:
        return html.Div(className="pagina", children=[
            html.H1("Contexto"), ui.alerta_error(sv.FaltaArchivo("Falta dashboard_data/resumen.json. Ejecute "
                                                                 "scripts/preparar_dashboard.py."), "la historia")])

    def lideres():
        return sv.tabla("tabla_lideres.csv")
    escenas = [
        ui.seguro(lambda: gancho(r), "el problema"),
        ui.seguro(lambda: datos_tarea(r), "los datos y la tarea"),
        ui.seguro(formulacion, "la formulación"),
        ui.seguro(lambda: proceso(r, len(lideres())), "el proceso"),
        ui.seguro(lambda: resultado(lideres(), r), "el resultado"),
    ]
    riel = html.Nav(className="riel", **{"aria-label": "Escenas"}, children=[
        html.A(str(k), href=f"#escena-{k}", className="riel-punto", title=t, **{"aria-label": f"Escena {k}: {t}"})
        for k, t in enumerate(ESCENAS, start=1)])
    return html.Div(className="historia", children=[riel, html.Div(escenas, className="escenas")])
