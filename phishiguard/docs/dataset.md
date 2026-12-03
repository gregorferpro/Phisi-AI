# Dataset utilizado

Todos los valores de este documento provienen de `evidence/dataset_report.json`, generado por
`python -m scripts.import_dataset` el 28/10/2026.

## Identificación

| Campo | Valor |
|---|---|
| Nombre | Phishing Email Detection (`Phishing_Email.csv`) |
| Autor / publicación original | Usuario «Cyber Cop» (`subhajournal`) en Kaggle |
| Página original | <https://www.kaggle.com/datasets/subhajournal/phishingemails> |
| URL de descarga usada | <https://huggingface.co/datasets/zefang-liu/phishing-email-dataset/resolve/main/Phishing_Email.csv> (copia directa publicada en Hugging Face por `zefang-liu`) |
| Licencia | GNU LGPL 3.0, según la ficha del espejo de Hugging Face. La ficha remite a la página de Kaggle para los detalles de licencia; no se verificó en Kaggle porque requiere iniciar sesión. |
| Idioma | Inglés |
| SHA-256 del archivo descargado | `18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97` |

## Estructura original

| Columna | Uso |
|---|---|
| `Unnamed: 0` | Índice; no se utiliza. |
| `Email Text` | Texto del correo → `text`. |
| `Email Type` | Etiqueta: `Safe Email` (11 322) / `Phishing Email` (7 328) → `label` (0 / 1). |

Registros originales: **18 650**.

## Preparación (`app/ml/dataset.py`)

| Paso | Registros eliminados |
|---|---:|
| Texto nulo o vacío tras quitar espacios | 19 |
| Etiqueta no reconocida | 0 |
| Textos idénticos con etiquetas contradictorias (todas las copias) | 533 |
| Duplicados exactos (se conserva la primera aparición) | 577 |
| **Total eliminado** | **1 129** |

Los 533 registros contradictorios corresponden a un único valor: el texto literal `empty`, que el dataset
original usa como marcador de correo sin contenido y que aparece con ambas etiquetas.

Además, durante la vectorización (`clean_text`) cada texto se trunca a 20 000 caracteres. El texto más largo
del dataset limpio mide 17 036 692 caracteres; la mediana es 915.

## Dataset final

| Clase | Registros | % |
|---|---:|---:|
| Legítimo (0) | 10 978 | 62,66 % |
| Phishing (1) | 6 543 | 37,34 % |
| **Total** | **17 521** | 100 % |

División estratificada 80/20 (`random_state=42`):

| Conjunto | Total | Legítimos | Phishing |
|---|---:|---:|---:|
| Entrenamiento | 14 016 | 8 782 | 5 234 |
| Prueba | 3 505 | 2 196 | 1 309 |

## Observación sobre la semántica de la etiqueta «Phishing Email»

`python -m scripts.limitations_check` extrae una muestra aleatoria de 10 textos de la clase phishing
(`random_state=42`; resultado en `evidence/limitaciones.json`). En esa muestra, 8 textos son publicidad no
solicitada (garantías de coche, hipotecas, reparación de crédito, logotipos, llamadas de conferencia…), 1 es una
secuencia de palabras aleatorias típica del spam y 1 es un fraude de «pago por adelantado». Ninguno es un intento de
robo de credenciales en sentido estricto.

Por tanto, la clase positiva de este dataset representa **correo malicioso o no deseado** (spam y fraude) más
que phishing de credenciales únicamente. Las métricas del modelo deben interpretarse con esa definición.

## Datos de demostración

`backend/data/demo/demo_emails.json` contiene dos correos **sintéticos**, redactados a mano para la demostración
(uno sospechoso y uno legítimo). No forman parte del dataset, no se usan para entrenar y no se usan para
justificar métricas. Las pruebas automáticas (`backend/tests/conftest.py`) usan además 20 frases sintéticas para
entrenar un modelo pequeño de prueba; ese modelo solo verifica el funcionamiento de la API.
