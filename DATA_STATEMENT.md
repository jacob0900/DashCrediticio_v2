# Declaración de los datos (DATA_STATEMENT)

Resumen de la declaración del capítulo 2 del libro (sección 2.1), en el formato de *datasheets for datasets* (Gebru et al., 2021).

| Aspecto | Descripción |
|---|---|
| Fuente | Competencia de Kaggle *Home Credit Default Risk* (2018), publicada por Home Credit Group: <https://www.kaggle.com/competitions/home-credit-default-risk> |
| Licencia y uso | Reglas de la competencia de Kaggle: uso para la competencia y con fines académicos o no comerciales. **Los datos no se redistribuyen** (no están en este repositorio); se descargan de Kaggle. |
| Unidad de análisis | Una solicitud de crédito (fila de `application_train`, identificada por `SK_ID_CURR`). |
| Variable respuesta | `TARGET` = 1 si el cliente tuvo dificultades de pago (definición de Home Credit). Prevalencia: 8.07 %. |
| Tablas usadas | `application_train`; agregados por cliente de `bureau`, `previous_application`, `installments_payments` y `POS_CASH_balance`; `credit_card_balance` solo en las 83 variables nuevas del Entregable 4. |
| Tamaño | 307,511 solicitudes: desarrollo 246,008 (80 %) y prueba 61,503 (20 %), partición estratificada con semilla 42. |
| Entradas | 483 del Entregable 3 (467 numéricas, 16 categóricas) + 45 variables nuevas comunes a todos los modelos = 528. ELAR-R con ingeniería de variables usa 83 (enmienda E1). Catálogo: `evidencia_ingenieria_variables/catalogo_variables.csv`. |
| Faltantes | Frecuentes: 11 columnas superan el 50 % (tarjeta de crédito, vivienda, `EXT_SOURCE_1`). Se imputan dentro de cada pliegue. |
| Periodo y geografía | Sin fecha de solicitud (las variables `DAYS_*` son relativas a la solicitud). Clientes de Home Credit, principalmente de Europa del Este y Asia. |
| Sesgo de selección | Solo hay solicitudes de clientes atendidos; no hay información de los rechazados. |
| Variables sensibles | `CODE_GENDER` y la edad (`DAYS_BIRTH`) están entre las entradas. No se usan como eje del análisis de errores. Un uso real exigiría revisión legal y de equidad. |
| Auditoría de fuga | Seis pruebas ejecutables (duplicados, variables que codifican la respuesta, preprocesamiento dentro del pliegue, vecindario fuera de pliegue, validación adversarial y uso de la prueba): todas pasan (capítulo 2, sección 2.4; `resultados_e4/auditoria_fuga.csv`). |
| Conjuntos adicionales | OpenML 31 (German credit, 1,000 filas), 42477 (Taiwan default, 30,000) y 1461 (Bank marketing, 45,211); se descargan automáticamente con `sklearn.datasets.fetch_openml`. |
| Usos no recomendados | Decisiones automáticas de crédito sin revisión humana; inferencias sobre grupos protegidos; uso fuera de la población de Home Credit sin volver a validar. |
