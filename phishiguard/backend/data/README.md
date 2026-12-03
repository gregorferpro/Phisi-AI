# backend/data

| Carpeta | Contenido |
|---|---|
| `raw/` | CSV original sin modificar (no se versiona). |
| `processed/` | `emails_clean.csv` (dataset preparado), `test_split.csv` (20 % de prueba) y `dataset_report.json` (informe de preparación). |
| `demo/` | `demo_emails.json`: **dos correos sintéticos de demostración**. No se usan para entrenar ni para calcular métricas. |

## Incorporar el dataset (desde la carpeta `backend`, con el entorno virtual activo)

```powershell
python -m scripts.download_dataset   # descarga Phishing_Email.csv en data/raw/
python -m scripts.import_dataset     # valida, limpia y genera data/processed/
python -m scripts.train_model        # entrena, compara, guarda y evalúa
```

Si no hay conexión a internet, descargue manualmente el archivo desde
<https://huggingface.co/datasets/zefang-liu/phishing-email-dataset> (o desde la página original de Kaggle
<https://www.kaggle.com/datasets/subhajournal/phishingemails>) y guárdelo como `data/raw/Phishing_Email.csv`.

## Usar otro dataset

Cualquier CSV con una columna de texto y una de etiqueta sirve:

```powershell
python -m scripts.import_dataset --input data/raw/mi_dataset.csv --text-column body --label-column label `
    --source-name "Nombre del dataset" --source-url "https://..." --license "Licencia"
```

Etiquetas reconocidas (sin distinguir mayúsculas): `phishing email`, `phishing`, `malicious`, `fraud`, `1` → phishing;
`safe email`, `safe`, `legitimate`, `legitimo`, `ham`, `0` → legítimo. Las demás se descartan y se cuentan en el informe.

La documentación completa del dataset utilizado está en [`docs/dataset.md`](../../docs/dataset.md).
