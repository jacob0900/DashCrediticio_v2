"""Pagina 1. Contexto (rubrica: criterios 1 y 6, 4 de 20 minutos).

Cinco escenas que aparecen con el scroll: el problema, los datos y la tarea, la
formulacion matematica, el proceso y el resultado con las conclusiones. La teoria
del modelo original (el stacking ponderado por desacuerdo), los limites y el trabajo
futuro estan en la pagina Modelos.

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
                                       f"La comparación del modelo original usa {entradas} variables construidas con las mismas tablas.")),
        ("Tipo de tarea", "Aprendizaje supervisado: clasificación binaria probabilística, con clases desbalanceadas y una "
                          "decisión sensible al coste."),
    ]
    objetivos = [
        "Ordenar a los solicitantes por riesgo (AUC).",
        "Estimar una probabilidad de incumplimiento confiable (calibrada).",
        "Decidir con un umbral que minimice el coste 10:1.",
        "Explicar cada decisión, variable por variable.",
        f"Probar si el modelo original, el {sv.nombre_original(prosa=True)}, supera a los modelos de referencia.",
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
    part, fx = m2["particion"], m2["frente_a_xgboost"]
    t = lideres.set_index("modelo")
    orig = sv.nombre_original()
    clasico = t.drop(index=[m for m in t.index if m in BOOSTING or th.es_elar(m)])["auc_prueba"].idxmax()
    pruebas = [(n, fx["pruebas"][k]["p_holm"]) for k, n in PRUEBAS]
    n_sig = sum(p < 0.05 for _, p in pruebas)
    tarjetas = html.Div(className="kpis kpis-grandes", children=[
        ui.kpi(f"{orig} (modelo original), AUC en la prueba", f"{t.loc['elar', 'auc_prueba']:.4f}", destacado=True,
               pildora=f"{fx['dif_prueba']:+.4f} frente a XGBoost",
               nota=f"El más alto de los {len(t)} modelos comparados. IC 95 % BCa de la diferencia: {t.loc['xgboost', 'ic95_bca']}."),
        ui.kpi("XGBoost, AUC en la prueba", f"{t.loc['xgboost', 'auc_prueba']:.4f}",
               nota=f"El mejor modelo de referencia. El stacking le gana en {fx['pliegues_ganados']} de "
                    f"{part['pliegues'] * part['repeticiones']} pliegues."),
        ui.kpi(f"{th.nombre_modelo(clasico)} (línea base), AUC en la prueba", f"{t.loc[clasico, 'auc_prueba']:.4f}",
               nota=f"El mejor modelo clásico. El stacking lo supera por {t.loc[clasico, 'elar_menos_modelo']:+.4f}."),
    ])
    return _escena(5, [
        html.Div(className="escena-cabeza", children=[
            _paso(5),
            html.H2(f"El {sv.nombre_original(prosa=True)} le gana a XGBoost: {fx['dif_prueba']:+.4f} de AUC, con significancia estadística."),
        ]),
        tarjetas,
        html.Div(className="veredicto", children=[
            _tarjeta("veredicto", tono="bien"),
            ui.sello("Supera a XGBoost", "sello-escena"),
            html.P([plots.titulo_forest(lideres) + ". ",
                    f"Frente a XGBoost, las {n_sig} pruebas pareadas rechazan la igualdad después de la corrección de Holm: ",
                    html.B("; ".join(f"{n} (p = {th.fmt_p(p)})" for n, p in pruebas)), ". ",
                    f"Todos se evaluaron con las mismas {part['variables']} variables, los mismos "
                    f"{part['pliegues'] * part['repeticiones']} pliegues y la misma prueba de {part['n_prueba']:,} solicitudes. ",
                    dcc.Link("Ver los resultados completos", href="/modelos"), "."], className="prosa"),
        ]),
        ui.seguro(lambda: conclusiones(lideres), "las conclusiones"),
    ])


def conclusiones(lideres) -> html.Div:
    """Conclusiones del modelo original, con las cifras leidas de entrega_modelo2/."""
    m2 = sv.modelo2()
    fx, fr, h2 = m2["frente_a_xgboost"], m2["friedman_home_credit"], m2["entre_conjuntos"]["H2"]
    t = lideres.set_index("modelo")
    mat = sv.tabla("matriz_auc_conjuntos.csv")
    err = sv.tabla("errores_subgrupo.csv")
    dist = sv.tabla("distribucion.csv").set_index("modelo")
    otros = t.drop(index="elar")
    todos4 = int((otros["pruebas_a_favor"] == 4).sum())
    ganadores = {th.CONJUNTOS.get(c, c): th.nombre_modelo(mat.loc[c].idxmax()) for c in mat.index}
    etq = err["grupo"].map(th.GRUPOS).fillna(err["grupo"]) + ": " + err["nivel"].astype(str)
    bajos = err.nsmallest(3, "auc_elar")
    pruebas = [fx["pruebas"][k]["p_holm"] for k, _ in PRUEBAS]
    items = [
        ("El stacking es el mejor en Home Credit", f"AUC {t.loc['elar', 'auc_prueba']:.4f} en la prueba, el más alto de los "
                                                   f"{len(t)} modelos, y el mejor rango medio de Friedman ({t.loc['elar', 'rango_medio_friedman']:.2f})."),
        ("Le gana a XGBoost con significancia", f"{fx['dif_prueba']:+.4f} de AUC en la prueba (IC 95 % BCa {t.loc['xgboost', 'ic95_bca']}); "
                                                f"{sum(p < 0.05 for p in pruebas)} de 4 pruebas con p de Holm < 0.05; gana en "
                                                f"{fx['pliegues_ganados']} de 10 pliegues; δ de Cliff = {fx['cliff']:+.2f}."),
        ("Supera a todos los modelos de referencia", f"Los {len(otros)} quedan por debajo con 4 de 4 pruebas significativas en "
                                                     f"{todos4} de {len(otros)} casos, incluido XGBoost con 500 trials "
                                                     f"({t.loc['xgb500', 'elar_menos_modelo']:+.4f})."),
        ("Consistente en otros conjuntos", f"Es el mejor en {h2['m2_mejor_en']} de {h2['conjuntos_evaluados']} conjuntos adicionales "
                                           f"y no es significativamente peor en ninguno (H2 se cumple). "
                                           + "; ".join(f"{k}: {v}" for k, v in ganadores.items()) + "."),
        ("Generaliza a la prueba", f"El stacking pasa de {dist.loc['elar', 'auc_externo_media']:.4f} en la validación externa a "
                                   f"{dist.loc['elar', 'auc_prueba']:.4f} en la prueba; ningún modelo pierde más de "
                                   f"{abs(min(0.0, dist['degradacion'].min())):.4f} de AUC."),
        ("Los modelos fallan en los mismos clientes", "; ".join(f"{etq[i]} ({f['auc_elar']:.2f})" for i, f in bajos.iterrows()) + "."),
    ]
    return html.Div(className="conclusiones", children=[
        html.H3("Conclusiones"),
        html.Div(className="limites", children=[html.Div([html.H4(a), html.P(b)], className="limite") for a, b in items]),
        html.P(f"Friedman con {fr['k']} modelos en {fr['N']} sub-bloques: χ² = {fr['chi2']:.1f}, p = {th.fmt_p(fr['p'])}. "
               f"Fuentes: entrega_modelo2/ (tabla_lideres.csv, resumen_modelo2.json, matriz_auc_conjuntos.csv, distribucion.csv y "
               f"errores_subgrupo.csv), generada desde los resultados del {sv.nombre_original(prosa=True)} (RESUMEN.md del modelo #2).", className="nota"),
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
