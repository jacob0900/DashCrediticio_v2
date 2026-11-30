"""Tabla de costo de mantenimiento de cada modelo (pagina «Modelos», pestana «Comparación»).

Lee solo archivos del repositorio y escribe ``dashboard_data/costos_mantenimiento.csv``
y ``dashboard_data/costos_supuestos.json``. Uso, desde la raiz:

    python scripts/preparar_costos.py

Fuentes
-------
* ``entrega_modelo2/tabla_lideres.csv``: AUC en la prueba (protocolo del modelo #2, 787 variables).
* ``entrega_modelo2/resumen_modelo2.json``: miembros del stacking (24), cross-fitting J = 3 y la
  ablacion A2 (stacking lineal = mismo stacking sin la modulacion por desacuerdo).
* ``fuentes/tiempos_home_credit_e10.json``: tiempo MEDIDO de un ajuste con hiperparametros fijos
  sobre todo el desarrollo de Home Credit (246 008 filas) mas la prediccion de la prueba
  (``experiments/e10_igualdad.py`` del repositorio anterior, ``info_<modelo>.t_s``).
* ``fuentes/tiempos_taiwan_modelo2.csv``: segundos de ajuste del stacking y de random forest
  en el MISMO experimento (Taiwan default, 15 000 filas). Home Credit no tiene el tiempo del
  stacking en este repositorio, asi que se ESTIMA: tiempo de random forest en Home Credit por el
  cociente stacking / random forest medido en Taiwan.

Supuestos de costo (editables abajo)
------------------------------------
* Reentrenar una vez al mes (12 veces al ano).
* Una maquina de 16 vCPU en la nube (AWS m7i.4xlarge, us-east-1, bajo demanda: 0.8064 USD/h),
  con el mismo tiempo que el equipo donde se midio.
* TRM: 3 309.55 COP por dolar (18 de noviembre de 2026).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
USD_HORA = 0.8064          # AWS m7i.4xlarge, us-east-1, bajo demanda
TRM = 3309.55              # COP por USD, 18-nov-2026
REENTRENOS_ANO = 12

NOMBRES = {"elar": "Stacking ponderado por desacuerdo", "stacking_lineal": "Stacking lineal (sin desacuerdo)",
           "xgboost": "XGBoost", "catboost": "CatBoost", "lightgbm": "LightGBM", "logistica": "Regresión logística",
           "random_forest": "Random forest", "knn": "KNN", "arbol": "Árbol de decisión", "naive_bayes": "Naive Bayes"}


def main() -> None:
    lideres = pd.read_csv(RAIZ / "entrega_modelo2" / "tabla_lideres.csv", encoding="utf-8-sig").set_index("modelo")
    m2 = json.loads((RAIZ / "entrega_modelo2" / "resumen_modelo2.json").read_text(encoding="utf-8"))
    hc = json.loads((RAIZ / "fuentes" / "tiempos_home_credit_e10.json").read_text(encoding="utf-8"))
    tw = pd.read_csv(RAIZ / "fuentes" / "tiempos_taiwan_modelo2.csv", encoding="utf-8-sig").set_index("modelo")

    miembros, J = int(m2["miembros"]), 3
    piezas_stacking = miembros * J + 1                      # 24 miembros x 3 copias + el combinador
    cociente = float(tw.loc["elar", "seg_ajuste"] / tw.loc["random_forest", "seg_ajuste"])
    seg_stacking = hc["info_random_forest"]["t_s"] * cociente

    auc = lideres["auc_prueba"].to_dict()
    auc["stacking_lineal"] = auc["elar"] - m2["ablacion_gamma_hc"]["dif_auc_prueba_vs_A2"]
    filas = []
    for k in ("elar", "stacking_lineal", "xgboost", "catboost", "lightgbm", "logistica", "random_forest", "knn",
              "arbol", "naive_bayes"):
        es_stacking = k in ("elar", "stacking_lineal")
        seg = seg_stacking if es_stacking else hc[f"info_{k}"]["t_s"]
        horas = seg / 3600
        usd_ano = horas * USD_HORA * REENTRENOS_ANO
        filas.append({
            "modelo": k, "nombre": NOMBRES[k], "auc_prueba": auc[k], "vs_xgboost": auc[k] - auc["xgboost"],
            "piezas": piezas_stacking if es_stacking else 1,
            "algoritmos": miembros + 1 if es_stacking else 1,
            "horas_reentreno": horas, "tiempo_estimado": es_stacking,
            "veces_xgboost": seg / hc["info_xgboost"]["t_s"],
            "usd_ano": usd_ano, "cop_ano": usd_ano * TRM,
        })
    t = pd.DataFrame(filas).sort_values("auc_prueba", ascending=False)
    t.round(6).to_csv(RAIZ / "dashboard_data" / "costos_mantenimiento.csv", index=False, encoding="utf-8-sig")
    supuestos = {"usd_hora": USD_HORA, "maquina": "AWS m7i.4xlarge (16 vCPU, 64 GiB), us-east-1, bajo demanda",
                 "trm": TRM, "fecha_trm": "2026-11-18", "reentrenos_ano": REENTRENOS_ANO,
                 "n_filas": int(hc["n_ajuste"]), "miembros": miembros, "copias_por_miembro": J,
                 "cociente_stacking_rf_taiwan": cociente,
                 "n_taiwan": int(tw.loc["elar", "n_entreno"])}
    (RAIZ / "dashboard_data" / "costos_supuestos.json").write_text(json.dumps(supuestos, ensure_ascii=False, indent=1),
                                                                   encoding="utf-8")
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
