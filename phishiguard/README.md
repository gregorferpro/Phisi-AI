# PhishiGuard

**Sistema Inteligente para la Detección de Correos Electrónicos Phishing mediante Inteligencia Artificial.**
Proyecto final de Inteligencia Artificial · Hito 2: prototipo funcional.

PhishiGuard clasifica correos como **PHISHING** o **LEGÍTIMO** con un modelo real de aprendizaje supervisado
(TF-IDF + Regresión Logística, comparada con Multinomial Naive Bayes). El modelo se entrenó con un dataset público.
El sistema guarda cada análisis en SQLite y lo muestra en un dashboard web.

| Componente | Tecnologías |
|---|---|
| Frontend | React 19 + Vite, JavaScript, Tailwind CSS 4, Lucide React, Recharts, Axios |
| Backend | Python, FastAPI, Uvicorn, SQLAlchemy 2, SQLite, Pydantic 2 |
| IA | scikit-learn (Pipeline, TfidfVectorizer, MultinomialNB, LogisticRegression), pandas, NumPy, joblib |

Resultados del modelo seleccionado sobre 3 505 correos de prueba: accuracy 0,9823, precision 0,9837, recall 0,9687,
F1 0,9761, 21 falsos positivos y 41 falsos negativos (`evidence/metrics.json`). Lea las
[limitaciones](docs/informe_tecnico_hito2.md#11-dificultades-y-limitaciones) antes de interpretarlos.

## Documentación

- [Informe técnico del Hito 2](docs/informe_tecnico_hito2.md)
- [Guion de demostración (≈ 7 min)](docs/guion_demostracion.md)
- [Dataset y preparación](docs/dataset.md)
- [Evidencias de ejecución](evidence/README.md)
- [Vincular una cuenta de Gmail](docs/vincular_gmail.md)
- API interactiva (Swagger): <http://localhost:8000/docs>, con el backend en marcha

## Estructura

```
phishiguard/
├── backend/
│   ├── app/
│   │   ├── main.py            # create_app(): CORS, manejo de errores, carga del modelo al iniciar
│   │   ├── config.py          # Variables de entorno
│   │   ├── database.py        # SQLAlchemy + SQLite
│   │   ├── dependencies.py
│   │   ├── models/            # ORM: tabla analyses
│   │   ├── schemas/           # Pydantic
│   │   ├── routers/           # health, analyze, analyses, stats, model
│   │   ├── services/          # análisis, historial, estadísticas, parser de correos
│   │   └── ml/                # preprocesamiento, dataset, entrenamiento, evaluación, predicción
│   ├── scripts/               # download/import dataset, train/evaluate, demo y limitaciones
│   ├── data/                  # raw/, processed/, demo/
│   ├── trained_models/        # modelo .joblib, metadatos, métricas JSON, matriz PNG
│   ├── tests/                 # pytest
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/ (components, pages, services, hooks, layouts, utils, data, App.jsx, main.jsx)
│   ├── scripts/               # check-api.mjs (conexión) y e2e-ui.mjs (prueba en navegador)
│   └── .env.example
├── docs/
├── evidence/
└── README.md
```

## Requisitos

- Windows 10/11
- Python 3.11 o superior (probado con 3.14.4)
- Node.js 20 o superior (probado con 24.18.0)
- Opcional, para la prueba E2E: Microsoft Edge (incluido en Windows)

## 1. Backend (carpeta `phishiguard/backend`)

```powershell
cd phishiguard\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # si PowerShell lo bloquea: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
copy .env.example .env                # opcional: ajustar configuración
```

### Dataset, entrenamiento y evaluación (en `backend`, con el entorno activo)

```powershell
python -m scripts.download_dataset    # descarga Phishing_Email.csv (≈ 52 MB) en data/raw/
python -m scripts.import_dataset      # valida y limpia → data/processed/ + dataset_report.json
python -m scripts.train_model         # compara NB y LR, guarda el mejor y ejecuta la evaluación
python -m scripts.evaluate_model      # (opcional) reevalúa el modelo guardado → metrics.json + PNG
python -m scripts.demo_predictions    # predicción real de los dos correos de demostración
```

El entrenamiento tarda entre 1,5 y 7 minutos, según el equipo (incluye validación cruzada de 5 particiones para
ambos modelos). Si no hay internet, consulte [`backend/data/README.md`](backend/data/README.md).

### Ejecutar la API

```powershell
uvicorn app.main:app --reload
```

- API: <http://localhost:8000/api>
- Swagger: <http://localhost:8000/docs>

El modelo se carga una sola vez al iniciar. Si no existe, la API arranca igual: `/api/health` muestra
`model_loaded: false` y `/api/analyze` responde 503 con las instrucciones.

### Pruebas (en `backend`)

```powershell
python -m pytest -v
```

## 2. Frontend (carpeta `phishiguard/frontend`)

```powershell
cd phishiguard\frontend
npm install
npm run dev                           # http://localhost:5173
```

Otros comandos (con el backend en marcha; los dos últimos también necesitan `npm run dev`):

```powershell
npm run build                         # compilación de producción
npm run check:api -- --analyze        # prueba de conexión frontend-backend (Axios + CORS)
npm run test:e2e                      # prueba funcional en Edge; guarda capturas en ../evidence/screenshots
```

> `npm run test:e2e` crea análisis reales en la base de datos configurada en el backend.

## Variables de entorno

| Archivo | Variable | Valor predeterminado | Descripción |
|---|---|---|---|
| `backend/.env` | `DATABASE_URL` | `sqlite:///phishiguard.db` | Base de datos (ruta relativa a `backend`) |
| | `MODEL_DIR` | `trained_models` | Carpeta del modelo verificado |
| | `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes permitidos |
| | `STORE_EMAIL_BODY` | `true` | Guardar el cuerpo por defecto |
| | `LOG_LEVEL` | `INFO` | Nivel de registro |
| | `ADMIN_USERNAME` / `ADMIN_PASSWORD` | `admin` / `admin` | Credenciales de acceso |
| | `SESSION_HOURS` | `8` | Duración de la sesión |
| | `SECRET_KEY` | autogenerada en `backend/.secret_key` | Firma las sesiones y cifra el permiso de Google |
| | `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | — | Credenciales para «Continuar con Google» (ver `docs/vincular_gmail.md`) |
| | `MAILBOX_*` | ver `docs/vincular_gmail.md` | Opciones de la revisión de Gmail |
| `frontend/.env` | `VITE_API_URL` | `http://localhost:8000/api` | URL de la API |

## Demostración rápida

1. Inicie el backend y el frontend como se indica arriba. Después, inicie sesión con `admin` / `admin`.
2. En **Analizar correo**, pulse «Ejemplo sospechoso» y después **Analizar con IA**. Repita con «Ejemplo legítimo».
3. Revise **Historial**, **Estadísticas** y **Modelo de IA**.

Los ejemplos son correos sintéticos de demostración; el resultado que se muestra es siempre la predicción real del
modelo. El guion completo está en [`docs/guion_demostracion.md`](docs/guion_demostracion.md).

## Inicio de sesión y cuentas

Al abrir <http://localhost:5173> aparece la pantalla de acceso con tres opciones:

- **Continuar con Google:** solo pide nombre y correo, así que funciona para cualquier cuenta de Google sin advertencias ni lista de usuarios de prueba. La primera vez crea la cuenta automáticamente. Aparece cuando la configuración con Google está hecha.
- **Crear cuenta** con nombre, correo y contraseña (mínimo 8 caracteres, guardada con hash scrypt).
- **Administrador:** usuario `admin`, contraseña `admin`. Se cambian con `ADMIN_USERNAME` / `ADMIN_PASSWORD` en `backend/.env`.

Cada usuario tiene **su propio historial, estadísticas, Gmail vinculado y correos enviados**. Solo el administrador
puede hacer la configuración inicial con Google. La sesión dura 8 horas (`SESSION_HOURS`).

## Base de datos

**SQLite** (`backend/phishiguard.db`) a través de SQLAlchemy. No requiere instalar ningún servidor y se crea
automáticamente al iniciar el backend. Tablas:

| Tabla | Contenido |
|---|---|
| `users` | Usuarios: administrador, registrados y de Google |
| `analyses` | Historial de análisis (por usuario) |
| `gmail_accounts` | Gmail vinculado de cada usuario (token cifrado) |
| `sent_messages` | Correos enviados desde PhishiGuard (por usuario) |
| `app_settings` | Credenciales de Google de la configuración inicial (secreto cifrado) |

Las columnas nuevas se agregan solas a las bases de datos de versiones anteriores, y los datos antiguos se asignan
al administrador.

## Vincular Gmail (opcional)

Después de iniciar sesión, PhishiGuard ofrece vincular Gmail con el botón **«Continuar con Google»**. El usuario
elige su cuenta en la página de Google, pulsa «Continuar» y vuelve a PhishiGuard; no copia ninguna contraseña. El
botón también está en **Configuración → Vincular Gmail**.

PhishiGuard analiza los correos recientes y añade la etiqueta `PhishiGuard/Sospechoso` a los que el modelo clasifica
como phishing, sin borrar, mover ni marcar como leído ningún correo.

**Configuración única para el administrador (≈ 10-15 min):** la primera vez que se inicia sesión, PhishiGuard abre el
asistente **«Configuración inicial»**, que guía paso a paso por Google Cloud:

1. Crear el proyecto.
2. Habilitar la Gmail API.
3. Configurar la pantalla de consentimiento.
4. Agregar los usuarios de prueba.
5. Crear el cliente OAuth.

Tiene botones que abren cada página y otros para copiar los valores. Al final se pegan el ID y el secreto del
cliente en la propia web: PhishiGuard los comprueba con Google y los guarda cifrados, sin editar `.env` ni reiniciar.

**Redactar correo:** desde el menú lateral se pueden escribir y enviar correos con el Gmail vinculado. Antes de
enviar, el modelo de IA revisa el mensaje; si parece phishing, avisa y solo lo envía tras una confirmación explícita.

Guía paso a paso y limitaciones del modo de prueba (100 usuarios, aviso de app no verificada, nueva conexión cada
7 días): [`docs/vincular_gmail.md`](docs/vincular_gmail.md).

## Seguridad y privacidad

- El contenido de los correos se trata como datos no confiables: no se abren enlaces ni adjuntos, el HTML se convierte a texto y la interfaz lo muestra como texto plano.
- Puede elegir no guardar el cuerpo del correo (casilla en el formulario, valor predeterminado en Configuración o `STORE_EMAIL_BODY=false`).
- El acceso requiere iniciar sesión. Tras 5 intentos fallidos, el inicio de sesión se bloquea 5 minutos.
- Gmail se vincula con OAuth: PhishiGuard nunca ve la contraseña de Google. El permiso se guarda cifrado (Fernet), nunca vuelve al navegador y se revoca al desvincular. `backend/.secret_key` y `backend/.env` no se suben al repositorio.
- Los *logs* no incluyen el contenido de los correos y los errores no lo reflejan.
- El backend solo carga el `.joblib` de `MODEL_DIR` si su SHA-256 coincide con `model_metadata.json`. No copie modelos de fuentes desconocidas: joblib usa pickle.
- La configuración se realiza con variables de entorno.

## Limitaciones principales

Dataset en inglés: un correo legítimo en español se clasificó como phishing. Además, la clase «Phishing Email»
del dataset incluye spam y fraude. El sistema analiza solo el texto, sin cabeceras SPF/DKIM ni reputación de URL,
y las probabilidades no están calibradas. Es un prototipo local con un único administrador, sin HTTPS. Detalle completo en el
[informe](docs/informe_tecnico_hito2.md#11-dificultades-y-limitaciones).
