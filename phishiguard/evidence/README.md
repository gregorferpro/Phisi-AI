# Evidencias

Archivos generados por la ejecución real del sistema el 28/10/2026. Ningún valor fue escrito a mano.

| Archivo | Cómo se generó |
|---|---|
| `dataset_report.json` | `python -m scripts.import_dataset` (copia de `backend/data/processed/`) |
| `entrenamiento_log.txt` | Salida de consola de `python -m scripts.train_model` |
| `training_report.json` | Validación cruzada y prueba de ambos modelos (copia de `backend/trained_models/`) |
| `metrics.json` | `python -m scripts.evaluate_model` sobre el conjunto de prueba |
| `model_metadata.json` | Metadatos del modelo guardado, con su hash SHA-256 |
| `confusion_matrix.png` | Matriz de confusión del modelo seleccionado |
| `demo_predictions.json` | `python -m scripts.demo_predictions` con los dos correos de demostración |
| `limitaciones.json` | `python -m scripts.limitations_check` (muestra de la clase phishing y correos en español) |
| `pytest_resultados.txt` | `python -m pytest -v` en `backend/` |
| `check_api_resultados.txt` | `npm run check:api -- --analyze` en `frontend/` (backend en ejecución) |
| `e2e_resultados.txt`, `e2e_results.json` | `npm run test:e2e` en `frontend/` (backend y frontend en ejecución) |
| `screenshots/` | Capturas tomadas por la prueba E2E en Microsoft Edge (headless) |

Las capturas y la prueba E2E se ejecutaron con una base de datos SQLite temporal (`DATABASE_URL` apuntando a
`%TEMP%`), para no mezclar los datos de prueba con el historial de uso normal. Los análisis que aparecen en las
capturas son predicciones reales del modelo sobre los correos de demostración sintéticos.

En las capturas de página completa, la barra lateral fija solo se dibuja con la altura de la ventana; es un efecto
de la captura, no de la interfaz.
