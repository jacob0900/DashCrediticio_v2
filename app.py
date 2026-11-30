"""Dashboard del proyecto final de Machine Learning (capitulo 8).

Riesgo de incumplimiento en Home Credit (version para empresarios): que modelo conviene operar y un simulador.

Punto de entrada de una aplicacion Dash multipagina (``use_pages=True``):

* ``pages/01_contexto.py``   ->  /          historia en seis escenas
* ``pages/02_eda.py``        ->  /eda       exploracion con filtros
* ``pages/03_modelos.py``    ->  /modelos   tabla de lideres, validacion y prediccion en vivo

Local:   ``python app.py``            (http://127.0.0.1:8050)
Render:  ``gunicorn app:server``      (ver ``render.yaml``)
"""
from __future__ import annotations

import os

import dash
import dash_bootstrap_components as dbc
from dash import Dash, Input, Output, State, clientside_callback, dcc, html

from src import servicio as sv          # primero: evita que src/config.py importe torch
from src import theme as th

app = Dash(
    __name__,
    use_pages=True,
    external_stylesheets=[dbc.themes.BOOTSTRAP, th.GOOGLE_FONTS],
    suppress_callback_exceptions=True,
    title="Riesgo de incumplimiento en Home Credit",
    update_title=None,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"},
               {"name": "description", "content": "Riesgo de incumplimiento en Home Credit: contexto, exploración, "
                                                  "comparación de modelos con su costo de mantenimiento y simulador."}],
)
server = app.server          # Render: gunicorn app:server


def barra() -> html.Header:
    """Barra de navegacion: marca, las tres paginas y el alternador claro / oscuro."""
    paginas = sorted(dash.page_registry.values(), key=lambda p: p["module"])
    return html.Header(className="barra", children=[
        dcc.Link(href="/", className="marca", children=[
            html.Span(className="marca-simplex", **{"aria-hidden": "true"}),
            html.Span("Riesgo de incumplimiento", className="marca-texto")]),
        html.Nav(className="barra-nav", **{"aria-label": "Páginas"}, children=[
            dbc.NavLink(p["name"], href=p["relative_path"], active="exact", className="nav-enlace") for p in paginas]),
        html.Button(id="alternar-tema", className="boton-tema", n_clicks=0, type="button",
                    children=[html.Span(className="boton-tema-icono", **{"aria-hidden": "true"}),
                              html.Span("Modo oscuro", id="texto-tema")]),
    ])


def aviso_estado():
    """Aviso fijo cuando lo que se muestra no sale de los datos reales."""
    r = sv.resumen()
    if not r:
        return dbc.Alert(["Aún no existe ", html.Code("dashboard_data/"), ". Ejecute ",
                          html.Code("python scripts/preparar_dashboard.py"), " desde la raíz del repositorio."],
                         color="warning", className="aviso-estado")
    if r.get("demo"):              # resto del antiguo modo --demo: no se muestra nada como si fuera real
        return dbc.Alert([html.Strong("dashboard_data/ contiene datos sintéticos. "),
                          "Bórrelos y ejecute ", html.Code("python scripts/preparar_dashboard.py"), "."],
                         color="danger", className="aviso-estado")
    if not r.get("etapa_b"):
        return dbc.Alert([html.Strong("Algunas cifras no están disponibles (N/D). "),
                          "Los agregados de la exploración, el SHAP global, los calibradores de los modelos del E3, "
                          "las curvas ROC y de precisión y la matriz de confusión necesitan los "
                          "datos de Home Credit, que no están en este repositorio. Se calculan con ",
                          html.Code("python scripts/preparar_dashboard.py"), " donde exista ", html.Code("datos/"),
                          ". Todo lo demás sale de resultados reales del proyecto."],
                         color="warning", className="aviso-estado")
    return None


def pie() -> html.Footer:
    return html.Footer(className="pie", children=[
        html.P(["Proyecto final de Machine Learning, Universidad del Norte. Jesús David Barrios Valdes, "
                "Samuel David Chamorro Solorzano y Jacobo Londoño Baquero."]),
        html.P(["Datos de la competencia Home Credit Default Risk (Kaggle). No se redistribuyen: el dashboard "
                "solo usa agregados, modelos ya ajustados y resultados de predicción."]),
    ])


def serve_layout() -> html.Div:
    return html.Div(id="app", children=[
        dcc.Location(id="url"),
        dcc.Store(id="tema", storage_type="local", data="claro"),
        html.A("Saltar al contenido", href="#contenido", className="saltar"),
        barra(),
        aviso_estado(),
        html.Main(dash.page_container, id="contenido"),
        pie(),
    ])


app.layout = serve_layout

# Alternador claro / oscuro. Cambia la clase del body y los atributos que leen
# el CSS (variables) y Bootstrap; el valor queda en ``dcc.Store`` y los callbacks
# de cada pagina lo reciben para elegir la plantilla de Plotly.
clientside_callback(
    """
    function (clics, tema) {
        window.__clicsTema = window.__clicsTema || 0;
        var nuevo = tema === "oscuro" ? "oscuro" : "claro";
        if ((clics || 0) > window.__clicsTema) { nuevo = nuevo === "oscuro" ? "claro" : "oscuro"; }
        window.__clicsTema = clics || 0;
        var oscuro = nuevo === "oscuro";
        document.documentElement.setAttribute("data-theme", oscuro ? "dark" : "light");
        document.documentElement.setAttribute("data-bs-theme", oscuro ? "dark" : "light");
        document.body.classList.toggle("tema-oscuro", oscuro);
        document.body.classList.toggle("tema-claro", !oscuro);
        return [nuevo, oscuro ? "Modo claro" : "Modo oscuro"];
    }
    """,
    Output("tema", "data"), Output("texto-tema", "children"),
    Input("alternar-tema", "n_clicks"), State("tema", "data"),
)

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8050)), debug=False)
