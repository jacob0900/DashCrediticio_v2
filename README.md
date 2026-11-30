# Dash Crediticio v2 · Riesgo de incumplimiento en Home Credit

Versión para empresarios del dashboard del proyecto de Machine Learning (Universidad del Norte):
menos formulación matemática y la decisión de negocio al frente.

**Integrantes:** Jesús David Barrios Valdes, Samuel David Chamorro Solorzano y Jacobo Londoño Baquero.

## Páginas

| Ruta | Contenido |
|---|---|
| `/` | Contexto del problema |
| `/eda` | Exploración de los datos |
| `/modelos` | **¿Qué modelo conviene?** (AUC frente a costo de mantenimiento) y **Simulador** |

## Comparación de costo de mantenimiento

`scripts/preparar_costos.py` escribe `dashboard_data/costos_mantenimiento.csv` con, por modelo:
AUC en la prueba, diferencia frente a XGBoost, modelos entrenados que hay que mantener, horas para
reentrenar con las 246 008 solicitudes y cómputo en la nube al año (COP).

- Tiempos medidos: `fuentes/tiempos_home_credit_e10.json` (un ajuste con hiperparámetros fijos sobre todo el desarrollo).
- Tiempo del stacking: **estimado** (random forest en Home Credit × cociente stacking/random forest medido en Taiwan,
  `fuentes/tiempos_taiwan_modelo2.csv`).
- Supuestos de costo (editables en el script): 12 reentrenamientos al año, AWS m7i.4xlarge a 0.8064 USD/h, TRM 3 309.55.

```bash
pip install -r requirements_dashboard.txt
python scripts/preparar_costos.py   # solo si cambian las fuentes o los supuestos
python app.py                       # http://127.0.0.1:8050
```

En Render: `render.yaml` (plan gratuito, `gunicorn app:server`).
