# Reporte técnico — Hito 2: PhishiGuard

**Escuela Militar de Ingeniería (EMI) · Asignatura: Inteligencia Artificial · Proyecto final, Hito 2**

| Campo | Valor |
|---|---|
| Proyecto | PhishiGuard: sistema inteligente para la detección de correos phishing mediante IA |
| Versión del código | `0.2.0` (`backend/app/__init__.py`, `frontend/package.json`) |
| Fecha del análisis | 04/11/2026 |
| Autor(es) | *[completar]* |
| Docente | *[completar]* |

> **Método del reporte.** Este documento se elaboró leyendo el código fuente real del directorio `phishiguard/`, sus
> artefactos generados (`backend/trained_models/`, `backend/data/processed/`, `evidence/`) y la documentación
> existente (`README.md`, `docs/`). Cada afirmación indica el archivo que la respalda. Las rutas son relativas a
> `phishiguard/`. No se modificó el código. Las pruebas automatizadas se ejecutaron el 04/11/2026 sobre una base de datos
> temporal (sección 8). La base de datos real (`backend/phishiguard.db`) solo se consultó en **modo de solo lectura**, con
> consultas de esquema y recuentos agregados, sin leer el contenido de los correos ni las direcciones. No se incluyen
> tokens, contraseñas ni credenciales.
>
> El proyecto **no es un repositorio git**, así que no existe historial de commits que citar. Las dificultades de la
> sección 9 se respaldan con comentarios del código, pruebas y documentación.

---

## Índice

1. [Información general](#1-información-general)
2. [Arquitectura del sistema](#2-arquitectura-del-sistema)
3. [Modelo de Inteligencia Artificial](#3-modelo-de-inteligencia-artificial)
4. [Base de datos](#4-base-de-datos)
5. [Módulos implementados](#5-módulos-implementados)
6. [Integración con Gmail](#6-integración-con-gmail)
7. [API REST](#7-api-rest)
8. [Pruebas y resultados](#8-pruebas-y-resultados)
9. [Dificultades y soluciones](#9-dificultades-y-soluciones)
10. [Actividades pendientes](#10-actividades-pendientes)
11. [Evidencias recomendadas](#11-evidencias-recomendadas)
12. [Diagramas](#12-diagramas)

---

## 1. Información general

### 1.1 Nombre y objetivo

**PhishiGuard** es una aplicación web que clasifica correos electrónicos como **PHISHING** o **LEGÍTIMO** con un modelo
de aprendizaje supervisado entrenado sobre un dataset público. También permite vincular una cuenta de Gmail para analizar
automáticamente los correos recibidos y redactar correos que se revisan con el mismo modelo antes de enviarse
(`README.md`, `backend/app/main.py`).

- **Objetivo general:** detectar correos phishing mediante técnicas de procesamiento de texto (TF-IDF) y clasificación
  supervisada, e integrar el modelo en un prototipo funcional con persistencia e interfaz web.
- **Objetivos específicos verificables en el código:**
  1. Preparar y documentar un dataset público etiquetado (`backend/app/ml/dataset.py`, `backend/scripts/import_dataset.py`).
  2. Entrenar y comparar dos algoritmos y seleccionar uno con un criterio reproducible (`backend/app/ml/training.py`, `backend/scripts/train_model.py`).
  3. Evaluarlo con métricas estándar sobre datos no vistos (`backend/scripts/evaluate_model.py`).
  4. Exponerlo mediante una API REST con historial persistente y estadísticas (`backend/app/routers/`).
  5. Ofrecer una interfaz web con dashboard, análisis, historial, estadísticas y configuración (`frontend/src/pages/`).
  6. Integrar Gmail mediante OAuth 2.0 para analizar, etiquetar y enviar correos (`backend/app/services/google_client.py`, `backend/app/services/mailbox_service.py`).

### 1.2 Tecnologías y versiones

Las versiones mínimas declaradas están en `backend/requirements.txt` y `frontend/package.json`. Las versiones
**instaladas** se obtuvieron el 04/11/2026 con `importlib.metadata` dentro del entorno `backend/.venv` y con `npm ls`.

| Capa | Tecnología | Declarada | Instalada |
|---|---|---|---|
| Lenguaje backend | Python | ≥ 3.11 (`README.md`) | 3.14.4 |
| API | FastAPI / Starlette | ≥ 0.115 | 0.162.0 / 1.10.0 |
| Servidor ASGI | Uvicorn | ≥ 0.30 | 0.54.0 |
| Validación | Pydantic | ≥ 2.7 | 2.14.1 |
| ORM | SQLAlchemy | ≥ 2.0 | 2.1.6 |
| Base de datos | SQLite (módulo `sqlite3` de Python) | — | — |
| Machine Learning | scikit-learn | ≥ 1.5 | 1.9.1 |
| Datos | pandas / NumPy | ≥ 2.2 / ≥ 1.26 | 3.1.0 / 2.5.4 |
| Serialización del modelo | joblib | ≥ 1.4 | 1.6.0 |
| Gráfica de la matriz de confusión | matplotlib | ≥ 3.8 | 3.11.2 |
| Cifrado | cryptography (Fernet) | ≥ 43 | 50.0.2 |
| Configuración | python-dotenv | ≥ 1.0 | 1.2.4 |
| Pruebas | pytest / httpx2 | ≥ 8.0 / — | 9.2.0 / 2.16.0 |
| Entorno frontend | Node.js | ≥ 20 (`README.md`) | 24.18.0 |
| Interfaz | React / React DOM | ^19.3.1 | 19.3.1 |
| Empaquetador | Vite / @vitejs/plugin-react | ^8.3.5 / ^6.1.2 | 8.3.5 / 6.1.2 |
| Estilos | Tailwind CSS (+ @tailwindcss/vite) | ^4.3.3 | 4.3.3 |
| Enrutamiento | react-router-dom | ^7.18.5 | 7.18.5 |
| Gráficas | Recharts | ^3.10.1 | 3.10.1 |
| Iconos | lucide-react | ^1.63.0 | 1.63.0 |
| Cliente HTTP | Axios | ^1.21.0 | 1.21.0 |
| Prueba E2E | playwright-core (canal Microsoft Edge) | ^1.64.1 | 1.64.1 |

Servicios externos (código fuente, sin SDK de terceros): Google OAuth 2.0, Gmail API v1, Google OpenID Connect
`userinfo` (`backend/app/services/google_client.py`), ipwho.is y rdap.org (`backend/app/services/provenance_service.py`).
Todas las llamadas HTTP salientes usan `urllib` de la biblioteca estándar.

### 1.3 Estructura real de carpetas

Se excluyen `node_modules/`, `.venv/`, `dist/` y cachés.

```
phishiguard/
├── README.md
├── REPORTE_TECNICO_HITO2.md          # este documento
├── backend/
│   ├── .env.example                  # plantilla de variables de entorno (no existe .env)
│   ├── .secret_key                   # clave Fernet autogenerada (secreta, no versionar)
│   ├── phishiguard.db                # base de datos SQLite real
│   ├── pytest.ini · requirements.txt
│   ├── app/
│   │   ├── main.py                   # create_app(): CORS, errores, routers, lifespan, sincronización periódica
│   │   ├── config.py                 # Settings (variables de entorno) y clave secreta
│   │   ├── database.py               # motor SQLAlchemy, init_db() y migraciones ligeras
│   │   ├── dependencies.py           # require_user, require_admin, get_predictor…
│   │   ├── ml/                       # preprocessing, dataset, training, evaluation, model_store, predictor, language
│   │   ├── models/                   # ORM: analysis, user, mailbox_account, sent_message, app_setting
│   │   ├── routers/                  # health, auth, analyze, analyses, stats, model, mailbox, compose, setup
│   │   ├── schemas/                  # Pydantic: analysis, auth, compose, mailbox, setup, stats, system
│   │   └── services/                 # analysis, stats, email_parser, google_client, mailbox, mailbox_account,
│   │                                 # compose, setup, user, auth, provenance, model
│   ├── data/
│   │   ├── raw/Phishing_Email.csv    # dataset original (52 034 604 bytes)
│   │   ├── processed/                # emails_clean.csv, test_split.csv, dataset_report.json
│   │   └── demo/demo_emails.json     # 2 correos sintéticos de demostración
│   ├── scripts/                      # download_dataset, import_dataset, train_model, evaluate_model,
│   │                                 # demo_predictions, limitations_check, paths
│   ├── trained_models/               # phishing_model.joblib, model_metadata.json, metrics.json,
│   │                                 # training_report.json, confusion_matrix.png
│   └── tests/                        # 11 archivos de prueba + conftest.py
├── frontend/
│   ├── index.html · vite.config.js · package.json · .env.example
│   ├── public/                       # favicon.svg, google-g.svg, bg-cyber.jpg
│   ├── scripts/                      # check-api.mjs, e2e-ui.mjs
│   └── src/
│       ├── App.jsx · main.jsx · index.css
│       ├── layouts/AppLayout.jsx
│       ├── pages/                    # Login, GoogleAuthCallback, Dashboard, Analyze, Compose, History,
│       │                             # Statistics, Model, Settings, NotFound
│       ├── components/               # ui, charts, AnalysesTable, AnalysisDetailModal, ExplanationPanel,
│       │                             # ProvenancePanel, ProbabilityMeter, ConfusionMatrix, MailboxCard,
│       │                             # GmailLinkModal, ConnectGmailButton, SetupWizard, SentSuccessModal,
│       │                             # ConfirmDeleteModal
│       ├── hooks/                    # useAuth, useTheme, useSettings, useApiStatus, useAsync,
│       │                             # useAutoRefresh, useDebounce, useSetupWizard
│       ├── services/api.js · utils/format.js · data/demoEmails.js
├── docs/                             # informe_tecnico_hito2.md, guion_demostracion.md, dataset.md, vincular_gmail.md
└── evidence/                         # salidas reales de scripts y pruebas + screenshots/
```

Fuera de `phishiguard/`, la raíz del espacio de trabajo contiene un prototipo anterior de escritorio (PyQt6: `main.py`,
`interfaz/`, `ia/`, `servicios/`…) que **no forma parte** de este reporte.

### 1.4 Estado actual de implementación

| Componente | Estado | Respaldo |
|---|---|---|
| Preparación del dataset | Funcional | `backend/data/processed/dataset_report.json` |
| Entrenamiento y comparación NB vs. LR | Funcional | `backend/trained_models/training_report.json`, `evidence/entrenamiento_log.txt` |
| Evaluación con métricas y matriz de confusión | Funcional | `backend/trained_models/metrics.json`, `confusion_matrix.png` |
| API REST (25 endpoints) | Funcional | `backend/app/routers/`, 142 pruebas pasadas |
| Autenticación (administrador, registro, Google) | Funcional | `backend/app/routers/auth.py`, `tests/test_auth.py`, `tests/test_users.py` |
| Análisis manual de correos | Funcional | `routers/analyze.py`, `tests/test_analyze.py` |
| Historial y estadísticas por usuario | Funcional | `services/analysis_service.py`, `services/stats_service.py` |
| Integración con Gmail (vincular, sincronizar, etiquetar) | Funcional, con limitaciones (sección 6.9) | `services/mailbox_service.py`. La base de datos real tiene 28 análisis con `source='gmail'`. |
| Redacción y envío con revisión de IA | Funcional | `services/compose_service.py`. La base de datos real tiene 3 envíos registrados. |
| Análisis de procedencia (SPF/DKIM/DMARC, IP, dominio) | Funcional (heurístico, no es parte del modelo de ML) | `services/provenance_service.py`, `tests/test_provenance.py` |
| Detección de idioma y aviso «poco fiable» | Funcional | `ml/language.py`, `tests/test_language.py` |
| Interfaz web | Funcional; rediseño visual del 04/11/2026 sin capturas nuevas | `frontend/src/`; la compilación de producción es correcta |
| Despliegue en servidor, HTTPS, CI | Pendiente | No hay archivos de despliegue ni de integración continua. |

---

## 2. Arquitectura del sistema

### 2.1 Arquitectura general

El sistema sigue una arquitectura **cliente-servidor en tres capas** que se ejecuta localmente:

1. **Presentación:** SPA en React servida por Vite (`http://localhost:5173`, `frontend/vite.config.js`).
2. **Aplicación:** API REST en FastAPI (`http://localhost:8000/api`, `backend/app/main.py`), organizada en
   *routers* → *services* → *models/ml*.
3. **Datos:** SQLite mediante SQLAlchemy (`backend/app/database.py`) y artefactos del modelo en disco
   (`backend/trained_models/`).

Además hay un **proceso fuera de línea** (scripts de `backend/scripts/`) que prepara el dataset, entrena y evalúa el modelo.
Solo produce los archivos que la API carga al iniciar.

Patrones observables en el código:

- **Fábrica de aplicación:** `create_app(settings)` permite crear instancias aisladas para las pruebas (`backend/app/main.py`, `tests/conftest.py`).
- **Inyección de dependencias de FastAPI:** `require_user`, `require_admin`, `get_predictor`, `get_effective_settings` (`backend/app/dependencies.py`).
- **Ciclo de vida (`lifespan`):** al iniciar se crea o migra la base de datos, se asegura el administrador, se carga el modelo **una sola vez** y se lanza la tarea periódica de Gmail (`backend/app/main.py`).
- **Transporte HTTP inyectable:** `Transport = Callable[...]` permite probar Google y Gmail con dobles de prueba (`backend/app/services/google_client.py`, `tests/test_mailbox.py`).

### 2.2 Frontend

- **Arranque:** `frontend/src/main.jsx` monta `BrowserRouter` y los proveedores de contexto `ThemeProvider`,
  `AuthProvider`, `SettingsProvider` y `ApiStatusProvider`.
- **Rutas** (`frontend/src/App.jsx`): `/login` y `/auth/google` son públicas. El resto (`/`, `/analizar`, `/redactar`,
  `/historial`, `/estadisticas`, `/modelo`, `/configuracion`) está protegido por `RequireAuth` y se carga de forma
  diferida (`lazy`).
- **Diseño** (`frontend/src/layouts/AppLayout.jsx`):
  - menú lateral flotante con seis módulos y barra de navegación inferior;
  - barra superior con saludo, indicador de Gmail (`GET /mailbox/status`) y menú de usuario (tema y cierre de sesión);
  - abre el asistente de configuración inicial (`SetupWizard`) para el administrador cuando Google no está configurado;
  - tras el inicio de sesión ofrece vincular Gmail (`GmailLinkModal`).
- **Cliente HTTP** (`frontend/src/services/api.js`):
  - instancia de Axios con `baseURL = VITE_API_URL` o `http://localhost:8000/api`;
  - un interceptor añade `Authorization: Bearer <token>`;
  - una respuesta 401 cierra la sesión.
- **Sesión** (`frontend/src/hooks/useAuth.jsx`): `{token, expiresAt, user}` se guarda en `localStorage`
  (`phishiguard-session`) y se cierra automáticamente al caducar.
- **Actualización automática** (`frontend/src/hooks/useAutoRefresh.js`): recarga cada 30 s cuando la pestaña está
  visible y al recuperar el foco. Se usa en Dashboard, Historial, Estadísticas, Redactar y `MailboxCard`.
- **Estilos:** Tailwind CSS 4 con utilidades propias (`glass`, `field`, `btn-*`) y tema oscuro predeterminado
  (`frontend/src/index.css`, `frontend/src/hooks/useTheme.jsx`).
- **Gráficas:** Recharts (`frontend/src/components/charts.jsx`).

### 2.3 Backend

- **Punto de entrada:** `backend/app/main.py`.
  - CORS restringido a `CORS_ORIGINS`, con métodos `GET`, `POST`, `DELETE` y cabeceras `Content-Type` y `Authorization`.
  - Manejador de errores 422 que **no refleja el valor recibido** y manejador 500 genérico que solo registra el tipo de excepción.
  - Los routers públicos son `health`, `auth` y `mailbox.public_router`. Los demás se registran con `dependencies=[Depends(require_user)]`.
- **Configuración** (`backend/app/config.py`):
  - `Settings` inmutable (`dataclass(frozen=True)`) cargada desde variables de entorno o `backend/.env`.
  - La clave secreta (`SECRET_KEY`) se toma del entorno o se genera y guarda en `backend/.secret_key`.
  - En el espacio de trabajo **no existe** `backend/.env`, así que rigen los valores predeterminados.
- **Autenticación** (`backend/app/services/auth_service.py`, `backend/app/services/user_service.py`):
  - token propio `base64url({"sub","exp"}).base64url(HMAC-SHA256)`, válido 8 h;
  - contraseñas con **scrypt** (n = 2¹⁴, r = 8, p = 1, sal de 16 bytes);
  - bloqueo de 5 minutos tras 5 intentos fallidos por IP (`LoginThrottle`, en memoria);
  - administrador definido por `ADMIN_USERNAME` y `ADMIN_PASSWORD` (predeterminados `admin`/`admin`).
- **Servicios:** cada router delega la lógica en `backend/app/services/*`. Los esquemas Pydantic
  (`backend/app/schemas/*`) validan la entrada y la salida.

### 2.4 Base de datos

SQLite en `backend/phishiguard.db` (`Settings.database_url`), accedida con SQLAlchemy 2 (ORM declarativo con `Mapped`).
`init_db()` crea las tablas y aplica **migraciones ligeras**:

- añade las columnas faltantes con `ALTER TABLE` (`_ADDED_COLUMNS`);
- elimina la tabla obsoleta `mailbox_accounts`;
- completa el idioma de los análisis antiguos (`_backfill_languages`).

Detalle en la sección 4.

### 2.5 Modelo de Inteligencia Artificial

`Pipeline(TfidfVectorizer → LogisticRegression)` de scikit-learn, guardado en `backend/trained_models/phishing_model.joblib`.
Se carga al iniciar la API **solo si su SHA-256 coincide** con `model_metadata.json` (`backend/app/ml/model_store.py`,
`backend/app/services/model_service.py`). Si no está disponible, la API arranca igualmente: `/api/health` informa
`model_loaded: false` y los endpoints que necesitan el modelo responden 503 (`backend/app/dependencies.py:get_predictor`).
Detalle en la sección 3.

### 2.6 Servicios externos

| Servicio | URL | Uso | Archivo |
|---|---|---|---|
| Google OAuth 2.0 | `accounts.google.com/o/oauth2/v2/auth`, `oauth2.googleapis.com/token`, `/revoke` | Inicio de sesión y vinculación de Gmail (PKCE) | `services/google_client.py` |
| Google OpenID Connect | `openidconnect.googleapis.com/v1/userinfo` | Nombre y correo al «Continuar con Google» | `services/google_client.py` |
| Gmail API v1 | `gmail.googleapis.com/gmail/v1/users/me` | Perfil, listado, lectura en formato *raw*, etiquetas, envío | `services/google_client.py` |
| ipwho.is | `https://ipwho.is/{ip}` | País, ciudad e ISP de la IP del servidor de origen | `services/provenance_service.py` |
| RDAP | `https://rdap.org/domain/{dominio}` | Fecha de registro del dominio del remitente | `services/provenance_service.py` |

Las consultas a ipwho.is y RDAP se pueden desactivar con `EXTERNAL_LOOKUPS=false`. Usan caché en memoria y un tiempo
límite de 4 s, y **solo envían la IP o el dominio**, nunca el contenido del correo (docstring de `provenance_service.py`).

### 2.7 Integración con Gmail

Se hace con OAuth 2.0 y la Gmail API REST, sin bibliotecas de Google. Los permisos solicitados son `gmail.modify` y
`gmail.send`. La sincronización periódica corre cada 5 minutos dentro del proceso del backend y etiqueta los correos
clasificados como phishing con `PhishiGuard/Sospechoso`. Detalle en la sección 6.

### 2.8 Comunicación entre componentes

| Origen → destino | Protocolo y formato | Autenticación |
|---|---|---|
| Navegador → Frontend | HTTP (Vite, puerto 5173) | — |
| Frontend → Backend | HTTP REST, JSON (Axios); la imagen de la matriz de confusión se pide como *blob* | `Authorization: Bearer` (token HMAC) |
| Backend → SQLite | SQLAlchemy (archivo local) | — |
| Backend → Modelo | Llamada en proceso (`PhishingPredictor.predict`) | — |
| Backend → Google y Gmail | HTTPS (`urllib`), JSON y `application/x-www-form-urlencoded` | `client_id`/`client_secret` + PKCE; `access_token` Bearer |
| Google → Backend | Redirección del navegador a `GET /api/mailbox/google/callback` | Parámetro `state` de un solo uso y PKCE |
| Backend → Frontend (tras OAuth) | Redirección 302 a `FRONTEND_URL`; el token de inicio de sesión va en el fragmento `#token=…` | — |
| Backend → ipwho.is / RDAP | HTTPS GET, JSON | Ninguna |

El diagrama de arquitectura está en la sección 12.1.

---

## 3. Modelo de Inteligencia Artificial

### 3.1 Algoritmo realmente utilizado

El modelo en producción es **Regresión Logística** (`LogisticRegression`) sobre representación **TF-IDF**, según
`backend/trained_models/model_metadata.json`:

- `"algorithm": "LogisticRegression"`, `"model_key": "logistic_regression"`;
- hiperparámetros: `C = 10`, `solver = "liblinear"`, `max_iter = 2000`, `random_state = 42`, `class_weight = null`.

El script de entrenamiento compara dos *pipelines* (`backend/app/ml/training.py:build_pipelines`):

| Clave | Pipeline |
|---|---|
| `multinomial_nb` | `TfidfVectorizer` → `MultinomialNB(alpha=0.1)` |
| `logistic_regression` | `TfidfVectorizer` → `LogisticRegression(C=10, max_iter=2000, solver="liblinear", random_state=42)` |

La Regresión Logística se seleccionó por tener el mayor F1 de phishing en validación cruzada (0,9781 frente a 0,9658)
(`training_report.json`, `selection_reason`).

### 3.2 Librerías de Machine Learning

- **scikit-learn:** `Pipeline`, `TfidfVectorizer`, `LogisticRegression`, `MultinomialNB`, `train_test_split`,
  `StratifiedKFold`, `cross_validate` y métricas (`accuracy_score`, `precision_score`, `recall_score`, `f1_score`,
  `confusion_matrix`, `classification_report`, `roc_auc_score`).
- **pandas** (lectura y limpieza del CSV) y **NumPy** (contribuciones por término).
- **joblib** (serialización con `compress=3`) y **matplotlib** (backend `Agg`, imagen de la matriz de confusión).

Respaldo: `backend/app/ml/training.py`, `evaluation.py`, `dataset.py`, `model_store.py`, `predictor.py`.

### 3.3 Dataset: nombre, origen y cantidad de registros

Fuente: `backend/data/processed/dataset_report.json` (generado por `scripts.import_dataset` el 28/10/2026) y
`docs/dataset.md`.

| Campo | Valor |
|---|---|
| Nombre | Phishing Email Detection (`Phishing_Email.csv`) |
| Autor | Usuario «Cyber Cop» (`subhajournal`) en Kaggle |
| Página original | <https://www.kaggle.com/datasets/subhajournal/phishingemails> |
| Descarga usada | Espejo en Hugging Face: `zefang-liu/phishing-email-dataset` (`scripts/paths.py`, `scripts/download_dataset.py`) |
| Licencia | GNU LGPL 3.0, según la ficha del espejo de Hugging Face (no verificada en Kaggle, según `docs/dataset.md`) |
| Idioma | Inglés |
| SHA-256 del CSV | `18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97` |
| Columnas | `Unnamed: 0` (índice, no se usa), `Email Text` (texto), `Email Type` (etiqueta) |
| Registros originales | **18 650** (`Safe Email`: 11 322; `Phishing Email`: 7 328) |
| Registros finales | **17 521** |

### 3.4 Distribución de clases

| Clase | Registros finales | % |
|---|---:|---:|
| Legítimo (0) | 10 978 | 62,66 % |
| Phishing (1) | 6 543 | 37,34 % |

El dataset está **moderadamente desbalanceado** (≈ 1,68 : 1). No se aplicó reponderación: `class_weight = null` en
`model_metadata.json`.

**Observación sobre la etiqueta.** `scripts/limitations_check.py` toma una muestra aleatoria de 10 textos de la clase
phishing (`random_state=42`, resultado en `evidence/limitaciones.json`). En ella, 8 son publicidad no solicitada, 1 es
texto aleatorio de spam y 1 es un fraude de pago por adelantado. La clase positiva representa, por tanto, **correo
malicioso o no deseado** en sentido amplio, no solo robo de credenciales (`docs/dataset.md`).

### 3.5 Limpieza y preprocesamiento

**a) Limpieza del dataset** (`backend/app/ml/dataset.py:prepare_dataset`), con los recuentos de `dataset_report.json`:

| Paso | Registros eliminados |
|---|---:|
| Texto nulo o vacío tras quitar espacios | 19 |
| Etiqueta no reconocida (`LABEL_MAP`) | 0 |
| Textos idénticos con etiquetas contradictorias (se eliminan todas las copias) | 533 |
| Duplicados exactos (se conserva la primera aparición) | 577 |
| **Total** | **1 129** |

Las etiquetas se normalizan con `normalize_label`: `phishing email`, `phishing`, `malicious`, `fraud` y `1` → 1;
`safe email`, `safe`, `legitimate`, `legitimo`, `ham` y `0` → 0. Los 533 contradictorios corresponden al marcador
literal `empty` (`docs/dataset.md`). Longitud del texto en caracteres: mínimo 4, mediana 915, media 2 863,2, máximo
17 036 692.

**b) Normalización del texto** (`backend/app/ml/preprocessing.py:clean_text`). Se usa como `preprocessor` del
`TfidfVectorizer`, por lo que el modelo guardado aplica la misma transformación al entrenar y al predecir:

1. Truncado a `MAX_TEXT_CHARS = 20 000` caracteres.
2. `html.unescape` y eliminación de etiquetas HTML.
3. Conversión a minúsculas.
4. Sustitución de URL por `urltoken`, de direcciones de correo por `emailtoken` y de números por `numtoken`.
5. Eliminación de caracteres no alfanuméricos (se conservan `áéíóúñü`) y compactación de espacios.

**c) Entrada del modelo** (`build_model_input`): `asunto + "\n" + cuerpo`. El remitente **no** se usa porque el dataset
no lo contiene.

### 3.6 Vectorización del texto

`TfidfVectorizer` (`backend/app/ml/training.py:_vectorizer`):

| Parámetro | Valor | Efecto |
|---|---|---|
| `preprocessor` | `clean_text` | Normalización descrita en 3.5 b |
| `stop_words` | `"english"` | Elimina palabras vacías del inglés |
| `ngram_range` | `(1, 2)` | Unigramas y bigramas |
| `min_df` | 2 | Descarta términos que aparecen en un solo documento |
| `max_df` | 0,95 | Descarta términos presentes en más del 95 % de los documentos |
| `max_features` | 50 000 | Vocabulario máximo (el modelo guardado tiene 50 000 términos, `vocabulary_size`) |
| `sublinear_tf` | `True` | Usa 1 + log(tf) |

Cada correo se representa como un vector disperso \(x \in \mathbb{R}^{50\,000}\) con pesos TF-IDF normalizados (L2, el
valor predeterminado de scikit-learn).

### 3.7 División de entrenamiento y prueba

`backend/scripts/train_model.py` usa `train_test_split(test_size=0.2, stratify=label, random_state=42)`:

| Conjunto | Total | Legítimos | Phishing |
|---|---:|---:|---:|
| Entrenamiento | 14 016 | 8 782 | 5 234 |
| Prueba (`data/processed/test_split.csv`) | 3 505 | 2 196 | 1 309 |

### 3.8 Entrenamiento y selección del modelo

Proceso de `backend/scripts/train_model.py` y `backend/app/ml/training.py`:

1. **Validación cruzada estratificada de 5 particiones** (`StratifiedKFold(shuffle=True, random_state=42)`), **solo**
   sobre el conjunto de entrenamiento. El *pipeline* completo se ajusta en cada partición, lo que evita fugas del
   vocabulario TF-IDF.
2. **Selección** (`select_best`): mayor F1 medio de la clase phishing. Si la diferencia con el segundo es menor que
   `F1_TIE_TOLERANCE = 0,005`, se elige el de mayor precisión. El conjunto de prueba **no** interviene en la elección.
3. Ambos modelos se reentrenan con todo el conjunto de entrenamiento y se evalúan en prueba a título informativo.
4. Se guarda el modelo seleccionado (`save_model`) y se ejecuta `evaluate_model`.

Resultados de la validación cruzada (`backend/trained_models/training_report.json`, media ± desviación estándar):

| Modelo | Accuracy | Precision | Recall | F1 | Tiempo CV | Tiempo de ajuste |
|---|---|---|---|---|---:|---:|
| Multinomial Naive Bayes | 0,9750 ± 0,0029 | 0,9853 ± 0,0020 | 0,9471 ± 0,0065 | 0,9658 ± 0,0041 | 94,9 s | 59,2 s |
| **Regresión Logística** | **0,9837 ± 0,0016** | 0,9810 ± 0,0038 | **0,9752 ± 0,0037** | **0,9781 ± 0,0022** | 87,7 s | 64,4 s |

Fecha de entrenamiento: `2026-10-28T15:32:07+00:00` (`model_metadata.json`). La salida de consola está en
`evidence/entrenamiento_log.txt`.

### 3.9 Archivos donde se almacena el modelo

| Archivo (`backend/trained_models/`) | Contenido | Generado por |
|---|---|---|
| `phishing_model.joblib` (958 756 bytes) | `Pipeline` completo (TF-IDF + clasificador) | `model_store.save_model` |
| `model_metadata.json` | Algoritmo, hiperparámetros, división, dataset, **SHA-256** `f8198cdc…3fccb` | `train_model.py` |
| `training_report.json` | Validación cruzada y prueba de ambos modelos | `train_model.py` |
| `metrics.json` | Métricas del modelo seleccionado en prueba | `evaluate_model.py` |
| `confusion_matrix.png` | Matriz de confusión | `evaluation.save_confusion_matrix_png` |

**Integridad:** `load_verified_model` recalcula el SHA-256 del `.joblib` y lo compara con el de `model_metadata.json`
antes de llamar a `joblib.load`. El motivo es que joblib usa *pickle*, que puede ejecutar código al deserializar
(docstring de `backend/app/ml/model_store.py`). La prueba `tests/test_model.py::test_tampered_model_is_rejected`
verifica que un modelo alterado se rechaza.

### 3.10 Cómo se realizan las predicciones

`backend/app/ml/predictor.py:PhishingPredictor.predict(subject, body)`:

1. `text = build_model_input(subject, body)`.
2. `p = pipeline.predict_proba([text])[0][índice_phishing]`.
3. `result = "phishing"` si \(p \ge 0{,}5\) (`DECISION_THRESHOLD`); en otro caso, `"legitimo"`.
4. Nivel de riesgo (`risk_level_for`): **bajo** si \(p < 0{,}30\), **medio** si \(0{,}30 \le p < 0{,}70\) y **alto** si
   \(p \ge 0{,}70\) (`RISK_THRESHOLDS`).
5. **Explicación:** para cada término presente, la contribución es su valor TF-IDF en el correo multiplicado por su
   coeficiente en la Regresión Logística (en Naive Bayes se usa la diferencia de log-probabilidades). Se devuelven los
   6 términos que más empujan hacia phishing y los 6 que más empujan hacia legítimo (`TOP_TERMS = 6`), el número de
   términos reconocidos y un descargo de responsabilidad.
6. **Idioma** (`backend/app/ml/language.py`):
   - cuenta palabras vacías del inglés y del español;
   - devuelve `desconocido` si hay menos de 6 palabras, `otro` si la proporción es menor del 5 %, y en otro caso `en` o `es`;
   - `reliable = idioma ∈ {en, desconocido}`; si no es fiable, se añade un aviso al resumen.

La predicción se usa en tres flujos: análisis manual (`services/analysis_service.py`), sincronización de Gmail
(`services/mailbox_service.py`) y revisión antes de enviar (`services/compose_service.py`).

### 3.11 Cómo se calculan las probabilidades

Para la Regresión Logística binaria, scikit-learn calcula

\[
P(\text{phishing}\mid x) = \sigma(w^\top x + b) = \frac{1}{1 + e^{-(w^\top x + b)}},
\]

donde \(x\) es el vector TF-IDF del correo, \(w\) los 50 000 coeficientes aprendidos y \(b\) el intercepto
(`predict_proba`). La contribución por término que muestra la interfaz es \(x_j \cdot w_j\), es decir, los sumandos
de \(w^\top x\) (`predictor.py:_term_weights` y `predict`). Las probabilidades **no están calibradas**: no se usa
`CalibratedClassifierCV` en el código.

### 3.12 Métricas reales

Fuente: `backend/trained_models/metrics.json` (copia en `evidence/metrics.json`), generado el 28/10/2026 sobre los 3 505
correos de prueba con umbral 0,5 y clase positiva phishing.

| Métrica | Valor |
|---|---|
| Accuracy | **0,9823** |
| Precision (phishing) | **0,9837** |
| Recall (phishing) | **0,9687** |
| F1-score (phishing) | **0,9761** |
| ROC AUC | 0,9974 |
| Falsos positivos / tasa | 21 / 0,96 % |
| Falsos negativos / tasa | 41 / 3,13 % |

**Matriz de confusión** (filas: etiqueta real; columnas: predicción):

| | Predicho legítimo | Predicho phishing |
|---|---:|---:|
| **Real legítimo** | 2 175 (VN) | 21 (FP) |
| **Real phishing** | 41 (FN) | 1 268 (VP) |

*Classification report:*

| Clase | Precision | Recall | F1 | Soporte |
|---|---|---|---|---:|
| Legítimo | 0,9815 | 0,9904 | 0,9859 | 2 196 |
| Phishing | 0,9837 | 0,9687 | 0,9761 | 1 309 |
| Macro promedio | 0,9826 | 0,9796 | 0,9810 | 3 505 |
| Promedio ponderado | 0,9823 | 0,9823 | 0,9823 | 3 505 |

Comparación en prueba, solo informativa (`training_report.json`): Naive Bayes obtuvo accuracy 0,9740, F1 0,9645,
19 FP y 72 FN.

**Ejemplos de demostración** (`evidence/demo_predictions.json`). Son correos sintéticos y no son métricas de rendimiento:

| Ejemplo | Esperado | Predicho | P(phishing) | Riesgo |
|---|---|---|---:|---|
| `demo-sospechoso` | phishing | phishing | 0,9444 | alto |
| `demo-legitimo` | legítimo | legítimo | 0,0100 | bajo |

**Límite de validez.** Con dos correos sintéticos en español (`evidence/limitaciones.json`), el sospechoso obtuvo 0,7987
(phishing), pero el legítimo se clasificó **erróneamente** como phishing (0,5814). Las métricas anteriores corresponden
solo a este dataset en inglés.

Los diagramas de entrenamiento y clasificación están en las secciones 12.2 y 12.3.

---

## 4. Base de datos

### 4.1 Motor

**SQLite 3**, archivo `backend/phishiguard.db` (≈ 276 KB), con SQLAlchemy 2 en modo ORM declarativo
(`backend/app/database.py`):

- `create_engine(..., connect_args={"check_same_thread": False})`;
- `sessionmaker(autoflush=False, expire_on_commit=False)`;
- una sesión por petición mediante la dependencia `get_db`.

Las fechas se guardan en UTC sin zona horaria, porque SQLite no la almacena (`models/analysis.py:utc_now`). La ruta se
configura con `DATABASE_URL`.

### 4.2 Tablas reales

Esquema obtenido del ORM (`backend/app/models/`) y verificado en `backend/phishiguard.db` con `PRAGMA table_info`
(solo lectura, 04/11/2026). **N** significa que la columna admite NULL.

**`users`** (`models/user.py`, 2 filas)

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | INTEGER | **PK**, autoincremental |
| `email` | VARCHAR(320) | NOT NULL, **UNIQUE**, índice `ix_users_email` |
| `name` | VARCHAR(120) | NOT NULL |
| `password_hash` | VARCHAR(300) | N (hash scrypt; nulo en cuentas de Google y en el administrador) |
| `google_sub` | VARCHAR(100) | N, **UNIQUE**, índice `ix_users_google_sub` |
| `is_admin` | BOOLEAN | NOT NULL |
| `created_at` | DATETIME | NOT NULL |

**`analyses`** (`models/analysis.py`, 28 filas)

| Campo | Tipo | Restricciones / significado |
|---|---|---|
| `id` | INTEGER | **PK**, autoincremental |
| `user_id` | INTEGER | N; referencia lógica a `users.id` |
| `sender` | VARCHAR(320) | N |
| `subject` | VARCHAR(500) | N |
| `body` | TEXT | N (nulo si el usuario no quiso guardar el cuerpo) |
| `body_stored` | BOOLEAN | NOT NULL |
| `body_length` | INTEGER | NOT NULL |
| `result` | VARCHAR(20) | NOT NULL, índice; `phishing` o `legitimo` |
| `phishing_probability` | FLOAT | NOT NULL |
| `risk_level` | VARCHAR(10) | NOT NULL, índice; `bajo`, `medio` o `alto` |
| `model_name` | VARCHAR(100) | NOT NULL |
| `explanation` | TEXT | N; JSON con términos, resumen, idioma y descargo |
| `source` | VARCHAR(20) | NOT NULL, `DEFAULT 'manual'`, índice; `manual` o `gmail` |
| `message_id` | VARCHAR(500) | N, índice; Message-ID de Gmail, para no analizar dos veces |
| `language` | VARCHAR(15) | N; `en`, `es`, `otro` o `desconocido` |
| `provenance` | TEXT | N; JSON del análisis de procedencia |
| `created_at` | DATETIME | NOT NULL, índice |

**`gmail_accounts`** (`models/mailbox_account.py`, 1 fila)

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | INTEGER | **PK** |
| `user_id` | INTEGER | N; referencia lógica a `users.id` (como máximo una cuenta por usuario, garantizado por `save_account`) |
| `email` | VARCHAR(320) | NOT NULL |
| `encrypted_refresh_token` | TEXT | NOT NULL; cifrado con **Fernet** |
| `needs_reauth` | BOOLEAN | NOT NULL |
| `scopes` | TEXT | NOT NULL, `DEFAULT ''` |
| `linked_at` | DATETIME | NOT NULL |

**`sent_messages`** (`models/sent_message.py`, 3 filas)

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | INTEGER | **PK** |
| `user_id` | INTEGER | N; referencia lógica a `users.id` |
| `to_addresses` | VARCHAR(2000) | NOT NULL |
| `subject` | VARCHAR(500) | N |
| `phishing_probability` | FLOAT | NOT NULL |
| `risk_level` | VARCHAR(10) | NOT NULL |
| `risk_acknowledged` | BOOLEAN | NOT NULL; enviado pese al aviso de phishing |
| `gmail_message_id` | VARCHAR(100) | NOT NULL |
| `created_at` | DATETIME | NOT NULL, índice |

El **cuerpo** de los correos enviados no se guarda.

**`app_settings`** (`models/app_setting.py`, 2 filas: `google_client_id` y `google_client_secret`)

| Campo | Tipo | Restricciones |
|---|---|---|
| `key` | VARCHAR(100) | **PK** |
| `value` | TEXT | NOT NULL; el secreto del cliente se guarda cifrado con Fernet (`services/setup_service.py`) |
| `updated_at` | DATETIME | NOT NULL |

### 4.3 Claves primarias, foráneas y relaciones

- **Claves primarias:** `id` en todas las tablas salvo `app_settings`, cuya clave es `key`.
- **Claves foráneas:** **no hay restricciones `FOREIGN KEY`** declaradas.
  - Ningún modelo usa `ForeignKey(...)` y `PRAGMA foreign_key_list` devuelve vacío en las cinco tablas.
  - Las columnas `user_id` son enteros indexados en el ORM.
  - La relación con `users` es **lógica**: la aplica la capa de servicios filtrando siempre por `user_id`
    (`analysis_service.list_analyses/get_analysis/delete_analysis`, `stats_service.compute_stats`,
    `mailbox_account_service.get_account`, `compose_service.list_sent`).
  - Tampoco se definen `relationship()` de SQLAlchemy.
- **Cardinalidades lógicas:**
  - `users` 1 — 0..N `analyses`;
  - `users` 1 — 0..1 `gmail_accounts` (`save_account` borra la anterior antes de insertar);
  - `users` 1 — 0..N `sent_messages`;
  - `app_settings` es independiente (configuración global).
- **Hallazgo técnico:** en la base de datos real **no existen** los índices `ix_analyses_user_id`,
  `ix_gmail_accounts_user_id` e `ix_sent_messages_user_id`.
  - La columna `user_id` se añadió a una base existente con `ALTER TABLE` (`database.py:_ADDED_COLUMNS`), y esa migración
    no crea índices.
  - Una base nueva sí los tendría, porque el ORM declara `index=True`.
  - La lista real de índices es: `ix_analyses_result`, `ix_analyses_created_at`, `ix_analyses_source`,
    `ix_analyses_message_id`, `ix_analyses_risk_level`, `ix_sent_messages_created_at`, `ix_users_google_sub` e
    `ix_users_email`.

El diagrama entidad-relación está en la sección 12.4.

### 4.4 Operaciones de almacenamiento y consulta

| Operación | Sentencia equivalente | Archivo |
|---|---|---|
| Guardar un análisis | `INSERT INTO analyses …` | `services/analysis_service.py:save_analysis` |
| Historial paginado con filtros | `SELECT … WHERE user_id=? [AND (sender ILIKE ? OR subject ILIKE ? OR body ILIKE ?)] [AND result=?] [AND risk_level=?] [AND source=?] ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?` + `COUNT(*)` | `analysis_service.list_analyses` |
| Detalle y borrado | `db.get(Analysis, id)` y comprobación de `user_id`; `DELETE` | `analysis_service.get_analysis/delete_analysis` |
| Estadísticas | `COUNT`, `GROUP BY result`, `GROUP BY risk_level`, `AVG(phishing_probability)`, serie diaria con desfase horario del cliente, últimos 5 | `services/stats_service.py:compute_stats` |
| Evitar duplicados de Gmail | `SELECT … WHERE message_id=? AND user_id=?` | `services/mailbox_service.py` |
| Usuarios | `SELECT … WHERE email=?` o `WHERE google_sub=?`; `INSERT` | `services/user_service.py` |
| Gmail vinculado | `DELETE` + `INSERT` (token cifrado); `UPDATE needs_reauth` | `services/mailbox_account_service.py` |
| Envíos | `INSERT INTO sent_messages`; `SELECT … ORDER BY created_at DESC LIMIT ?` | `services/compose_service.py` |
| Credenciales de Google | `DELETE` + `INSERT` en `app_settings` | `services/setup_service.py` |
| Migración al iniciar | `CREATE TABLE IF NOT EXISTS`, `ALTER TABLE ADD COLUMN`, `DROP TABLE IF EXISTS mailbox_accounts`, `UPDATE analyses SET language=?` | `database.py:init_db` |
| Asignar datos antiguos al administrador | `UPDATE … SET user_id=admin WHERE user_id IS NULL` | `user_service.ensure_admin` |

Contenido agregado de la base de datos real, consultado en solo lectura el 04/11/2026 (sin contenido de correos):

| Indicador | Valor |
|---|---|
| Usuarios | 2 (1 administrador, 1 cuenta de Google) |
| Análisis | 28, todos con `source = gmail` (22 phishing, 6 legítimos) |
| Idioma de los análisis | `es` 19, `otro` 4, `en` 3, `desconocido` 2 |
| Análisis con procedencia | 27 (veredicto: `verificado` 21, `sospechoso` 5, `sin_senales` 1) |
| Correos enviados | 3 (2 con `risk_acknowledged = 1`) |

Estos datos muestran el efecto de la limitación del idioma: 23 de los 28 correos reales no están en inglés y, por tanto,
se marcan como resultado «poco fiable».

---

## 5. Módulos implementados

Los seis módulos del menú están en `NAV_ITEMS` (`frontend/src/layouts/AppLayout.jsx`). A ellos se suman los módulos de
acceso, modelo de IA y configuración inicial. Los endpoints protegidos exigen `Authorization: Bearer`.

### 5.1 Autenticación (inicio de sesión y registro)

1. **Función:** acceso con usuario y contraseña, registro con correo o «Continuar con Google»; cada usuario ve solo
   sus datos.
2. **Frontend:**
   - `pages/LoginPage.jsx` (pestañas Iniciar sesión / Crear cuenta);
   - `pages/GoogleAuthCallbackPage.jsx` (lee `#token` del fragmento);
   - `hooks/useAuth.jsx`.
3. **Endpoints:** `GET /api/auth/providers`, `POST /api/auth/login`, `POST /api/auth/register`,
   `POST /api/auth/google/start`, `GET /api/auth/me` y `GET /api/mailbox/google/callback` (propósito `login`).
4. **Backend:**
   - el administrador se compara en tiempo constante (`hmac.compare_digest`) y los demás usuarios con scrypt;
   - el registro exige una contraseña de al menos 8 caracteres;
   - con Google, el usuario se busca por `google_sub` o por correo y se crea si no existe;
   - devuelve un token HMAC válido 8 h y bloquea con 429 tras 5 fallos
     (`routers/auth.py`, `services/user_service.py`, `services/auth_service.py`).
5. **Base de datos:** `users`.
6. **Relación con la IA:** ninguna directa.
7. **Estado:** **funcional** (`tests/test_auth.py`, `tests/test_users.py`).

### 5.2 Dashboard («Centro de seguridad»)

1. **Función:** resumen de la actividad del usuario.
   - indicadores: correos analizados, amenazas detectadas, correos legítimos y precisión (accuracy) del modelo;
   - gráfico de actividad de 7, 14 o 30 días;
   - dona de clasificación;
   - lista de análisis recientes;
   - aviso para vincular Gmail.
2. **Frontend:** `pages/DashboardPage.jsx`, `components/charts.jsx` (`TrendChart`, `ClassificationDonut`),
   `components/ui.jsx` (`StatCard`, `Card`), `components/AnalysisDetailModal.jsx` y `components/ConnectGmailButton.jsx`.
3. **Endpoints:** `GET /api/stats?days=…&tz_offset=…`, `GET /api/model/metrics`, `GET /api/mailbox/status` y
   `GET /api/analyses/{id}` (detalle).
4. **Backend:** `compute_stats` hace las agregaciones SQL. `model_metrics` lee `metrics.json`.
5. **Base de datos:** `analyses` (filtrada por `user_id`).
6. **Relación con la IA:** muestra resultados del modelo ya guardados y la accuracy real de la evaluación (0,9823).
7. **Estado:** **funcional**. Se actualiza cada 30 s (`useAutoRefresh`).

### 5.3 Análisis de correos

1. **Función:** clasificar un correo introducido en campos (remitente, asunto, cuerpo) o pegado completo con cabeceras.
   El resultado muestra la probabilidad, el nivel de riesgo, los términos más influyentes y la procedencia. Una casilla
   permite **no guardar el cuerpo**.
2. **Frontend:**
   - `pages/AnalyzePage.jsx` (modos «Campos» y «Correo completo», con validación en el cliente);
   - componentes `ProbabilityMeter.jsx`, `ExplanationPanel.jsx` (incluye el aviso de idioma) y `ProvenancePanel.jsx`;
   - correos sintéticos de demostración en `data/demoEmails.js`.
3. **Endpoints:** `POST /api/analyze` (201) y `GET /api/health` (estado del modelo, `useApiStatus`).
4. **Backend:** `routers/analyze.py` → `analysis_service.analyze_email`.
   - Validación Pydantic: cuerpo de 10 a 50 000 caracteres, correo completo de hasta 200 000 caracteres, formato del remitente.
   - Si se pega el correo completo, `email_parser.parse_raw_email_with_message` lo convierte: el HTML pasa a texto y los adjuntos se ignoran.
   - Después se ejecuta `predictor.predict`, luego `provenance_service.build_provenance` y finalmente el `INSERT`.
   - El log solo registra el id, el resultado y la probabilidad.
5. **Base de datos:** `INSERT INTO analyses` (`source = 'manual'`).
6. **Relación con la IA:** **directa**, porque invoca el modelo en cada petición.
7. **Estado:** **funcional** (`tests/test_analyze.py`, `tests/test_language.py`, `tests/test_provenance.py`).

### 5.4 Redacción de correos

1. **Función:** escribir un correo (Para, CC, Asunto, Mensaje), revisarlo con la IA y enviarlo con el Gmail vinculado.
   Si el modelo lo considera phishing y el idioma es fiable, el envío exige confirmación explícita.
2. **Frontend:**
   - `pages/ComposePage.jsx`: el botón «Revisar con IA» es obligatorio, el envío se habilita solo si la revisión
     corresponde al texto actual, la casilla de confirmación habilita «Enviar de todos modos» y se muestra la lista de
     últimos envíos;
   - `components/SentSuccessModal.jsx`, `ExplanationPanel.jsx`, `ProbabilityMeter.jsx`.
3. **Endpoints:** `POST /api/compose/check`, `POST /api/compose/send` (201 o 409 si exige confirmación),
   `GET /api/compose/sent` y `GET /api/mailbox/status`.
4. **Backend** (`services/compose_service.py`):
   - valida los destinatarios (máximo 20, sin duplicados) y rechaza asuntos con saltos de línea, para evitar la inyección
     de cabeceras (`schemas/compose.py`);
   - **vuelve a predecir en el servidor** y lanza `RiskConfirmationRequired` (409) si falta `acknowledge_risk`;
   - construye el MIME con `EmailMessage`, refresca el `access_token` y llama a `messages.send`.
5. **Base de datos:** `INSERT INTO sent_messages`, sin el cuerpo; lectura de `gmail_accounts`.
6. **Relación con la IA:** **directa**, porque la predicción condiciona el envío.
7. **Estado:** **funcional**.
   - Lo verifican las pruebas con una Gmail API simulada (`tests/test_setup_compose.py`).
   - La base de datos real contiene 3 envíos.

### 5.5 Historial

1. **Función:** listado paginado de los análisis propios, con búsqueda en remitente, asunto y cuerpo; filtros por
   resultado, riesgo y origen; detalle y eliminación.
2. **Frontend:** `pages/HistoryPage.jsx` (búsqueda con `useDebounce`, `?id=` en la URL para el detalle),
   `components/AnalysesTable.jsx` (insignias «Gmail» y «Poco fiable»), `AnalysisDetailModal.jsx` y
   `ConfirmDeleteModal.jsx`.
3. **Endpoints:** `GET /api/analyses?page&page_size&search&result&risk_level&source`, `GET /api/analyses/{id}` y
   `DELETE /api/analyses/{id}` (204).
4. **Backend:** `analysis_service.list_analyses/get_analysis/delete_analysis`. Si el análisis pertenece a otro usuario,
   responde 404.
5. **Base de datos:** `SELECT … ILIKE` con paginación y `DELETE` en `analyses`.
6. **Relación con la IA:** consulta resultados guardados. El detalle muestra la explicación almacenada en JSON.
7. **Estado:** **funcional** (`tests/test_history_and_stats.py`, `tests/test_users.py::test_users_only_see_their_own_data`).

### 5.6 Estadísticas

1. **Función:** indicadores y gráficas de 7, 30 o 90 días: total, porcentaje de phishing, riesgo alto, probabilidad
   media, evolución diaria, distribución por resultado y por nivel de riesgo, y resultados recientes.
2. **Frontend:** `pages/StatisticsPage.jsx` y `components/charts.jsx` (`ActivityChart`, `DistributionChart`, `RiskChart`).
3. **Endpoint:** `GET /api/stats`.
4. **Backend:** `stats_service.compute_stats`, con agrupación diaria según la zona horaria del cliente (`tz_offset`).
5. **Base de datos:** agregaciones sobre `analyses`.
6. **Relación con la IA:** indirecta, porque resume las salidas del modelo.
7. **Estado:** **funcional**.

### 5.7 Configuración

1. **Función:**
   - estado del Gmail vinculado: vincular, revisar ahora y desvincular (`MailboxCard`);
   - tema;
   - valor predeterminado de «guardar cuerpo», registros por página y rango de estadísticas, guardados en `localStorage`;
   - enlace a «Modelo de IA», visible solo para el administrador;
   - aviso si se usan las credenciales predeterminadas `admin`/`admin`.
2. **Frontend:** `pages/SettingsPage.jsx`, `components/MailboxCard.jsx`, `hooks/useSettings.jsx` y `hooks/useTheme.jsx`.
3. **Endpoints:** `GET /api/auth/me`, `GET /api/mailbox/status`, `POST /api/mailbox/sync`,
   `DELETE /api/mailbox/account` y `POST /api/mailbox/google/start`.
4. **Backend:** véase la sección 6.
5. **Base de datos:** `gmail_accounts`. Las preferencias de interfaz no se guardan en el servidor.
6. **Relación con la IA:** la sincronización manual ejecuta el modelo.
7. **Estado:** **funcional**.
   - Las preferencias son locales del navegador.
   - El endpoint `DELETE /api/setup/google` existe y `api.deleteGoogleCredentials` está definido en `services/api.js`,
     pero **ningún componente lo usa**, así que no hay botón para borrar las credenciales de Google desde la interfaz.

### 5.8 Integración con Gmail

Módulo transversal (vinculación, sincronización automática y manual, etiquetado). Su estado es **funcional, con
limitaciones**. Se documenta en la sección 6.

### 5.9 Modelo de IA (módulo adicional)

1. **Función:** mostrar los metadatos, las métricas, la comparación de algoritmos, la matriz de confusión y los datos del
   dataset.
2. **Frontend:** `pages/ModelPage.jsx` y `components/ConfusionMatrix.jsx`.
   - Se accede desde Configuración (solo el administrador ve el enlace).
   - La ruta `/modelo` **no está restringida** a administradores: cualquier usuario autenticado puede abrirla por URL,
     y el backend solo exige sesión.
3. **Endpoints:** `GET /api/model/info`, `GET /api/model/metrics` y `GET /api/model/confusion-matrix.png`.
4. **Backend:** `routers/model.py` lee los JSON y la imagen de `trained_models/`.
5. **Base de datos:** no la usa.
6. **Relación con la IA:** **directa** (información del modelo cargado).
7. **Estado:** **funcional** (`tests/test_model.py`).

### 5.10 Configuración inicial de Google (módulo adicional)

1. **Función:** asistente de 8 pasos (Inicio, Proyecto, Gmail API, Consentimiento, Usuarios, Cliente, Credenciales,
   Listo) que guía al administrador por Google Cloud y guarda el ID y el secreto del cliente desde la web.
2. **Frontend:** `components/SetupWizard.jsx` (`STEPS`, `CREDENTIALS_STEP = 6`) y `hooks/useSetupWizard.jsx`.
3. **Endpoints:** `GET /api/setup/status`, `POST /api/setup/google` y `DELETE /api/setup/google` (los dos últimos
   requieren administrador, 403 en otro caso).
4. **Backend:**
   - `GoogleOAuth.verify_client_credentials` canjea un código ficticio: la respuesta `invalid_grant` indica credenciales
     válidas e `invalid_client` indica credenciales incorrectas;
   - el secreto se guarda cifrado;
   - `effective_settings` da prioridad a las credenciales guardadas en la base de datos sobre las de `.env`.
5. **Base de datos:** `app_settings`.
6. **Relación con la IA:** ninguna.
7. **Estado:** **funcional** (`tests/test_setup_compose.py`).

### 5.11 Análisis de procedencia (submódulo de análisis)

1. **Función:** análisis forense **heurístico**, complementario al modelo:
   - autenticación SPF/DKIM/DMARC (cabecera `Authentication-Results`, con preferencia por la de `mx.google.com`);
   - primera IP pública de las cabeceras `Received` y su ubicación;
   - antigüedad del dominio (RDAP);
   - diferencias entre `Reply-To`, `Return-Path` y el remitente;
   - dominios que imitan a 16 marcas (normalización tipo *leet*: `paypa1` → `paypal`);
   - dominios de los enlaces;
   - frases típicas de estafa (expresiones regulares en español e inglés).
2. **Veredictos:**
   - `probable_estafa`: alguna señal alta, dos o más medias sin positivos, o modelo fiable que indica phishing junto con
     al menos una señal media;
   - `sospechoso`: alguna señal media, o modelo fiable que indica phishing;
   - `verificado`: hay positivos y no hay señales;
   - `sin_senales`: en otro caso.
3. **Frontend:** `components/ProvenancePanel.jsx`.
4. **Backend:** `services/provenance_service.py`. El resultado se guarda en `analyses.provenance`.
5. **Relación con la IA:** combina el resultado del modelo en el veredicto, pero **no** es aprendizaje automático y no
   alimenta al clasificador.
6. **Estado:** **funcional** (`tests/test_provenance.py`, 15 pruebas).

---

## 6. Integración con Gmail

### 6.1 Método de autenticación

**OAuth 2.0, flujo de código de autorización con PKCE (S256)**, implementado a mano (`services/google_client.py`):

- `OAuthStateStore.create(purpose, user_id)` genera un `state` aleatorio de 32 bytes y un `code_verifier` de 64 bytes.
  Guarda en memoria `{verifier, purpose, user_id, expires_at = +600 s}`.
- `authorization_url` construye la URL de `accounts.google.com`:
  - siempre con `response_type=code`, `code_challenge` y `code_challenge_method=S256`;
  - para Gmail, además `access_type=offline`, `prompt=consent` e `include_granted_scopes=true`;
  - para el inicio de sesión, `prompt=select_account`.
- El *callback* público `GET /api/mailbox/google/callback` consume el `state` (de un solo uso) y canjea el `code` con su
  `code_verifier` en `oauth2.googleapis.com/token` (`routers/mailbox.py`).
- La verificación del usuario (huella, Face ID, código) la realiza **Google en su propia página**. PhishiGuard nunca ve
  la contraseña de Google (`docs/vincular_gmail.md`).

### 6.2 API utilizada

**Gmail API REST v1** (`https://gmail.googleapis.com/gmail/v1/users/me`) mediante `GmailApi` (`services/google_client.py`):

| Método | Llamada REST | Uso |
|---|---|---|
| `email_address` | `GET /profile` | Correo de la cuenta vinculada |
| `list_message_ids` | `GET /messages?q=…&maxResults=…` | Identificadores de mensajes |
| `get_raw_message` | `GET /messages/{id}?format=raw` | Mensaje RFC 822 completo (base64url) |
| `get_or_create_label` | `GET /labels`, `POST /labels` | Etiqueta anidada `PhishiGuard/Sospechoso` |
| `add_label` | `POST /messages/{id}/modify` (`addLabelIds`) | Etiquetar el correo |
| `send_raw` | `POST /messages/send` | Enviar el correo redactado |

### 6.3 Permisos OAuth

| Flujo | Scopes | Archivo |
|---|---|---|
| Vincular Gmail | `https://www.googleapis.com/auth/gmail.modify`, `https://www.googleapis.com/auth/gmail.send` | `google_client.py:SCOPES` |
| Iniciar sesión con Google | `openid`, `email`, `profile` | `google_client.py:LOGIN_SCOPES` |

El callback **rechaza** la vinculación si no se concedió `gmail.modify` o si Google no entregó `refresh_token`. Sin
`gmail.send` la cuenta se vincula, pero `can_send = false` y el envío responde 400 con instrucciones
(`routers/mailbox.py`, `services/compose_service.py`).

### 6.4 Obtención de mensajes

`services/mailbox_service.py:sync_mailbox`:

1. Descifra el `refresh_token` guardado (Fernet) y obtiene un `access_token` con `grant_type=refresh_token`.
2. Lista los mensajes con la consulta `in:inbox newer_than:{MAILBOX_LOOKBACK_DAYS}d` y
   `maxResults = MAILBOX_MAX_MESSAGES`. Los valores predeterminados son 7 días y 25 mensajes. Solo se lee la primera
   página de resultados, sin paginación.
3. Descarga cada mensaje en formato *raw*. Leerlo por la API no lo marca como leído (docstring del módulo).
4. `email_parser.parse_raw_bytes` extrae el remitente, el asunto y el cuerpo. Se prefiere `text/plain`; si no existe, el
   HTML se convierte a texto. Los adjuntos y los tipos no textuales se omiten.

### 6.5 Proceso de análisis automático

Para cada mensaje (`mailbox_service.py`):

1. Clave de deduplicación: `Message-ID` o, si falta, `gmail:{id}`.
2. Si ya existe un análisis con esa clave para el usuario, se omite. Si ese análisis antiguo no tenía procedencia, se
   completa sin volver a clasificarlo.
3. Si el cuerpo tiene menos de 10 caracteres, se omite.
4. En otro caso, `save_analysis(..., source="gmail")` ejecuta el modelo y la procedencia y guarda el resultado. El cuerpo
   se guarda según `STORE_EMAIL_BODY` (verdadero por defecto).
5. Si el idioma no es fiable, el correo se cuenta como `unreliable` y **no se etiqueta**.
6. Si el resultado es `phishing`, se cuenta y, si `MAILBOX_APPLY_LABEL` es verdadero, se etiqueta.

Respuesta (`schemas/mailbox.py:MailboxSyncResult`): `fetched`, `analyzed`, `skipped`, `phishing`, `labeled`,
`unreliable`, `errors`, `started_at` y `finished_at`.

Un `threading.Lock` global impide dos sincronizaciones simultáneas: la segunda recibe «Ya hay una sincronización en
curso».

### 6.6 Frecuencia de sincronización

- **Automática:** `periodic_mailbox_sync` en `main.py` es una tarea `asyncio` creada en el `lifespan` si
  `MAILBOX_SYNC_INTERVAL_MINUTES > 0`. El valor predeterminado es **5 minutos** (`config.py`).
  - Espera el intervalo antes de cada ciclo: la primera sincronización ocurre 5 minutos después de arrancar.
  - En cada ciclo recorre los usuarios con Gmail vinculado (`linked_user_ids`) y ejecuta `sync_mailbox` en un hilo
    (`asyncio.to_thread`).
  - Solo funciona **mientras el backend está en ejecución**.
- **Manual:** `POST /api/mailbox/sync`, desde `MailboxCard` («Revisar ahora») o `GmailLinkModal`.
- **Interfaz:** se refresca cada 30 s (`useAutoRefresh`).

### 6.7 Etiquetado de mensajes sospechosos

`GmailApi.get_or_create_label` crea, si faltan, la etiqueta padre `PhishiGuard` y la hija `PhishiGuard/Sospechoso`
(`labelListVisibility=labelShow`, `messageListVisibility=show`). Después `add_label` la añade con `messages.modify`.
El nombre se configura con `MAILBOX_LABEL`. El código **solo añade** etiquetas: nunca las quita, ni borra, archiva o
mueve correos (`tests/test_mailbox.py::test_sync_reads_without_modifying_and_labels_only_phishing`). Un error al
etiquetar se registra en `errors` sin detener la sincronización.

### 6.8 Tratamiento de errores

| Situación | Tratamiento | Archivo |
|---|---|---|
| `state` inválido, caducado o reutilizado | Redirección a `/configuracion?gmail=error&motivo=…` | `routers/mailbox.py` |
| Usuario cancela en Google; falta el permiso de Gmail; falta `refresh_token` | Mensaje específico en la redirección | `routers/mailbox.py` |
| `invalid_grant` al refrescar o 401 de Gmail | `GoogleAuthExpiredError` → `needs_reauth = true` → «volver a conectar» | `google_client.py`, `mailbox_service.py`, `compose_service.py` |
| 403 por Gmail API deshabilitada | `_forbidden_message` devuelve el enlace para habilitarla con el `?project=` detectado | `google_client.py` |
| 403 por scope insuficiente | Mensaje para volver a vincular marcando las casillas | `google_client.py` |
| Sin conexión con Google | `GoogleApiError("No se pudo conectar con Google (…)")` | `google_client.py:urllib_transport` |
| Token no descifrable (cambió `SECRET_KEY`) | `StoredTokenError` → «vuelva a vincular» | `mailbox_account_service.py` |
| Error de sincronización manual | 400 (sin cuenta) o 502 (Google); se guarda en `mailbox_last_error` | `routers/mailbox.py` |
| Error en la sincronización periódica | Se registra un aviso en el log y se guarda por usuario, sin detener el bucle | `main.py` |
| Fallo de revocación al desvincular | Se ignora; la cuenta se elimina localmente | `google_client.py:revoke` |

### 6.9 Manejo de credenciales y privacidad

- El **refresh token** se guarda cifrado con Fernet (`SECRET_KEY` o `backend/.secret_key`). Nunca se devuelve al
  navegador: `MailboxStatus` solo expone la dirección enmascarada (`ma*****@dominio`) con `mask_address`.
- El **secreto del cliente OAuth** se guarda cifrado en `app_settings`. El ID se muestra enmascarado (`mask_client_id`).
- **Desvincular** borra la fila y revoca el token en Google (`DELETE /api/mailbox/account`).
- **Logs:** solo registran metadatos (identificadores, recuentos, dirección enmascarada), nunca el contenido ni los
  destinatarios (`analysis_service.py`, `mailbox_service.py`, `compose_service.py`).
- El token de inicio de sesión con Google viaja en el **fragmento** de la URL, que el navegador no envía a ningún
  servidor (`routers/mailbox.py:_login_callback`).
- **Limitaciones de privacidad observadas:**
  - Con el valor predeterminado `STORE_EMAIL_BODY=true`, el cuerpo de los correos importados de Gmail se guarda **en
    texto plano** en SQLite.
  - Con `EXTERNAL_LOOKUPS=true`, la IP del servidor de origen y el dominio del remitente se envían a ipwho.is y rdap.org.
  - Los estados OAuth, el último resultado de sincronización y el bloqueo por intentos fallidos se guardan **en
    memoria** y se pierden al reiniciar.
  - La app de Google no está verificada. Según `docs/vincular_gmail.md`: en modo prueba, solo pueden vincularse hasta
    100 usuarios de prueba y el permiso caduca a los 7 días; publicada sin verificar, se muestra la advertencia «Google no
    verificó esta app» y el límite es de 100 personas en total.

El diagrama de secuencia está en la sección 12.5.

---

## 7. API REST

Base: `http://localhost:8000`. Documentación interactiva generada por FastAPI en `/docs` (Swagger) y `/openapi.json`.
Columna «Auth»: **Pública**, **Usuario** (token Bearer) o **Admin**. Se implementan **25 endpoints**; todos los archivos
están en `backend/app/routers/`.

| Método | Ruta | Descripción | Parámetros | Respuesta | Auth | Archivo |
|---|---|---|---|---|---|---|
| GET | `/api/health` | Estado del servicio, la BD y el modelo | — | `HealthResponse`: `status`, `version`, `database`, `model_loaded`, `model_name`, `model_error`, `store_email_body_default` | Pública | `health.py` |
| GET | `/api/auth/providers` | Formas de inicio de sesión disponibles | — | `{google: bool, registration: true}` | Pública | `auth.py` |
| POST | `/api/auth/login` | Inicio de sesión con usuario o correo y contraseña | Cuerpo `{username, password}` | 200 `LoginResponse {access_token, token_type, expires_at, user}`; 401; 429 | Pública | `auth.py` |
| POST | `/api/auth/register` | Crear cuenta | Cuerpo `{name, email, password ≥ 8}` | 201 `LoginResponse`; 409 duplicado; 422; 429 | Pública | `auth.py` |
| POST | `/api/auth/google/start` | URL de «Continuar con Google» | — | `{authorization_url}`; 400 si Google no está configurado | Pública | `auth.py` |
| GET | `/api/auth/me` | Usuario de la sesión | — | `CurrentUser` (+ `default_credentials`) | Usuario | `auth.py` |
| GET | `/api/mailbox/google/callback` | Retorno de Google (login o vinculación); oculto en Swagger | Query `code`, `state`, `error` | 302 a `/auth/google#token=…` o a `/configuracion?gmail=…` | Pública (protegida por `state` + PKCE) | `mailbox.py` |
| POST | `/api/analyze` | Analizar un correo y guardarlo | Cuerpo `{sender?, subject?, body?, raw_email?, store_body?}` | 201 `AnalyzeResponse` (detalle + `label`, `explanation`, `provenance`); 422; 503 sin modelo | Usuario | `analyze.py` |
| GET | `/api/analyses` | Historial paginado | Query `page ≥ 1`, `page_size 1-100`, `search ≤ 200`, `result`, `risk_level`, `source` | `PaginatedAnalyses {items, total, page, page_size, pages}` | Usuario | `analyses.py` |
| GET | `/api/analyses/{analysis_id}` | Detalle de un análisis propio | Ruta `analysis_id` | `AnalysisDetail`; 404 | Usuario | `analyses.py` |
| DELETE | `/api/analyses/{analysis_id}` | Eliminar un análisis propio | Ruta `analysis_id` | 204; 404 | Usuario | `analyses.py` |
| GET | `/api/stats` | Estadísticas del historial | Query `days 1-365` (30), `tz_offset -840…840` (0) | `StatsResponse {total, phishing, legitimo, phishing_percentage, high_risk, risk_distribution, average_phishing_probability, by_day[], days, recent[]}` | Usuario | `stats.py` |
| GET | `/api/model/info` | Metadatos del modelo cargado | — | `{loaded, error, metadata, decision_threshold, risk_thresholds}` | Usuario | `model.py` |
| GET | `/api/model/metrics` | Métricas reales de evaluación | — | `{evaluation, training, dataset}`; 404 sin métricas | Usuario | `model.py` |
| GET | `/api/model/confusion-matrix.png` | Imagen de la matriz de confusión | — | `image/png`; 404 | Usuario | `model.py` |
| GET | `/api/mailbox/status` | Estado del Gmail vinculado | — | `MailboxStatus {google_configured, linked, needs_reauth, can_send, user (enmascarado), label, apply_label, lookback_days, max_messages, auto_sync_minutes, store_body, last_sync, last_error}` | Usuario | `mailbox.py` |
| POST | `/api/mailbox/google/start` | URL de «Vincular Gmail» | — | `{authorization_url}`; 400 | Usuario | `mailbox.py` |
| DELETE | `/api/mailbox/account` | Desvincular Gmail y revocar el token | — | 204; 404 | Usuario | `mailbox.py` |
| POST | `/api/mailbox/sync` | Analizar ahora los correos recientes | — | `MailboxSyncResult`; 400 sin cuenta; 502 error de Google; 503 sin modelo | Usuario | `mailbox.py` |
| POST | `/api/compose/check` | Revisar un borrador con la IA (no guarda nada) | Cuerpo `{subject ≤ 300, body 1-50 000}` | `ComposeCheckResponse {result, label, phishing_probability, risk_level, explanation, language, reliable, requires_confirmation}` | Usuario | `compose.py` |
| POST | `/api/compose/send` | Enviar con el Gmail vinculado | Cuerpo `{to[], cc[], subject, body, acknowledge_risk}` | 201 `SentMessageOut`; 409 `{detail, check}` si exige confirmación; 400; 502 | Usuario | `compose.py` |
| GET | `/api/compose/sent` | Últimos envíos | Query `limit 1-50` (10) | `SentMessageOut[]` | Usuario | `compose.py` |
| GET | `/api/setup/status` | Estado de la configuración inicial | — | `SetupStatus {google_configured, source, client_id (enmascarado), redirect_uri, javascript_origin, gmail_linked, can_configure}` | Usuario | `setup.py` |
| POST | `/api/setup/google` | Comprobar con Google y guardar las credenciales | Cuerpo `{client_id, client_secret}` | `SetupStatus`; 400 credenciales rechazadas; 403 | Admin | `setup.py` |
| DELETE | `/api/setup/google` | Borrar las credenciales guardadas | — | 204; 403 | Admin | `setup.py` |

Comportamiento común (`backend/app/main.py`):

- **422:** devuelve `{detail, errors[{field, message}]}` sin reflejar el valor recibido.
- **500:** devuelve `{"detail": "Error interno del servidor."}`.
- **401:** incluye `WWW-Authenticate: Bearer`.

---

## 8. Pruebas y resultados

### 8.1 Pruebas automatizadas existentes (backend, pytest)

Ejecución del 04/11/2026 con `python -m pytest -q` en `backend/` (Python 3.14.4):

```
142 passed in 11.64s
```

Las pruebas crean una base SQLite **temporal** por prueba y un **modelo pequeño entrenado con 20 frases sintéticas**
(`tests/conftest.py`). Ese modelo solo verifica la API y no se usa para reportar rendimiento. Desactivan las consultas
externas (`external_lookups=False`) y la sincronización periódica. Las llamadas a Google y Gmail se sustituyen por un
transporte simulado (`FakeGoogle` en `tests/test_mailbox.py`).

| Archivo | Pruebas | Qué verifica |
|---|---:|---|
| `test_analyze.py` | 13 | Predicción real; validaciones (vacío, corto, remitente, longitudes); errores que no reflejan la entrada; correo completo multiparte y HTML; opción de no guardar el cuerpo |
| `test_auth.py` | 17 | Login `admin`/`admin`; 10 rutas protegidas responden 401; `/health` es pública; tokens falsos o caducados se rechazan; 429 tras 5 fallos; credenciales configurables |
| `test_health_and_errors.py` | 6 | Arranque y salud; Swagger; 500 genérico; 404; CORS permitido y rechazado |
| `test_history_and_stats.py` | 9 | Almacenamiento, paginación, búsqueda, filtros, detalle y borrado; persistencia tras reiniciar; estadísticas |
| `test_language.py` | 10 | Detección en/es/otro/desconocido; análisis en español marcado «poco fiable»; la sincronización no etiqueta lo poco fiable; la revisión en español no exige confirmación; relleno del idioma en filas antiguas |
| `test_mailbox.py` | 15 | URL de consentimiento con PKCE; token guardado cifrado; `state` inválido o reutilizado; cancelación; solo se etiqueta el phishing; no se reanaliza; permiso caducado; desvincular revoca; migración de BD antigua; Gmail API deshabilitada |
| `test_ml_pipeline.py` | 14 | `clean_text`; normalización de etiquetas; preparación del dataset; validación de columnas; métricas; criterio de desempate |
| `test_model.py` | 11 | Información y métricas; **modelo manipulado rechazado**; modelo ausente (503/404); umbrales de riesgo; carga y predicción con el **modelo real entrenado** |
| `test_provenance.py` | 15 | Correo bancario auténtico «verificado»; PayPal suplantado «probable estafa»; sin cabeceras; sin red; dominios imitadores; IP privadas; procedencia en la sincronización y en el correo pegado |
| `test_setup_compose.py` | 18 | Configuración inicial (cifrado, rechazo, formato, borrado); revisión sin guardar; envío legítimo; destinatarios duplicados; 409 sin confirmación; validación e inyección de cabeceras; requiere Gmail y permiso de envío |
| `test_users.py` | 14 | Hash scrypt; registro y validaciones; **aislamiento entre usuarios**; solo el administrador configura Google; «Continuar con Google» crea o enlaza cuentas; cada usuario vincula su Gmail |
| **Total** | **142** | |

### 8.2 Pruebas funcionales

| Prueba | Comando | Último resultado registrado | Respaldo |
|---|---|---|---|
| Conexión frontend-backend (Axios, CORS, 401, análisis, consulta y borrado) | `npm run check:api -- --analyze` | 9/9 comprobaciones correctas (04/11/2026, 16:39) | `evidence/check_api_resultados.txt` |
| Prueba E2E en Microsoft Edge (Playwright) | `npm run test:e2e` | 23 pasos correctos, 0 fallidos (04/11/2026, 20:04) | `evidence/e2e_results.json`, `evidence/screenshots/` |
| Compilación de producción del frontend | `vite build` | Correcta (04/11/2026, este análisis; salida en una carpeta temporal) | — |
| Predicciones de demostración | `python -m scripts.demo_predictions` | 2/2 coinciden con lo esperado | `evidence/demo_predictions.json` |
| Comprobación de limitaciones | `python -m scripts.limitations_check` | El legítimo en español se clasificó como phishing | `evidence/limitaciones.json` |
| Uso real con Gmail | Sincronización real | 28 análisis de Gmail y 3 envíos en la BD real | `backend/phishiguard.db` (recuentos de solo lectura) |

En este análisis **no se ejecutaron** la prueba E2E ni `check:api`, porque el backend en marcha usa la base de datos
real y ambas crean análisis en ella (`README.md`: «`npm run test:e2e` crea análisis reales en la base de datos
configurada»).

### 8.3 Resultados comprobables

- Métricas del modelo: sección 3.12 (`backend/trained_models/metrics.json`).
- Comparación de algoritmos: sección 3.8 (`training_report.json`).
- 142/142 pruebas automatizadas pasadas (ejecución de este análisis).
- Integridad del modelo: SHA-256 `f8198cdc0c78257cb3024d943551a36541f4cfaf0ddc5e2ad2293624f0d3fccb`
  (`model_metadata.json`), verificado en cada arranque.

### 8.4 Errores conocidos e inconsistencias detectadas

1. **Documentación desactualizada respecto al código:**
   - `README.md` y `docs/vincular_gmail.md` dicen que el sistema analiza «solo el texto, sin SPF, DKIM ni DMARC». El
     **modelo de ML** solo usa el texto, pero desde la incorporación de `services/provenance_service.py` el sistema sí
     analiza SPF/DKIM/DMARC y las cabeceras `Received` de forma heurística.
   - `README.md` (sección Estructura) indica «models/ ORM: tabla analyses». Hay cinco tablas.
   - En sus limitaciones, `README.md` habla de «un único administrador», pero el sistema es multiusuario.
   - `backend/.env.example` muestra `# MAILBOX_SYNC_INTERVAL_MINUTES=0`, mientras que el valor predeterminado real es
     5 (`config.py`, `docs/vincular_gmail.md`).
2. **Evidencias desfasadas:**
   - `evidence/pytest_resultados.txt` registra 141 pruebas; hoy hay 142.
   - `evidence/e2e_resultados.txt` (21 pasos, 19:14) es anterior a `e2e_results.json` (23 pasos, 20:04).
   - Las capturas de `evidence/screenshots/` son **anteriores al rediseño visual** del 04/11/2026.
   - `frontend/scripts/e2e-ui.mjs` se adaptó al nuevo diseño, pero no se ha vuelto a ejecutar.
3. **Índices ausentes** en las columnas `user_id` de la base real (sección 4.3).
4. **Ruta `/modelo`** accesible por URL para cualquier usuario autenticado (sección 5.9).
5. **Endpoint sin interfaz:** `DELETE /api/setup/google` no tiene botón en la interfaz (sección 5.7).

### 8.5 Limitaciones

Respaldo: `docs/informe_tecnico_hito2.md` §11, `docs/dataset.md`, código y datos reales.

1. **Idioma:** el modelo se entrenó en inglés. En la BD real, 23 de los 28 correos de Gmail no están en inglés y se
   marcan «poco fiables». La mitigación (`ml/language.py`) avisa, pero no corrige la clasificación.
2. **Semántica de la etiqueta:** la clase phishing del dataset incluye spam y fraude (`evidence/limitaciones.json`).
3. **Probabilidades no calibradas:** los umbrales del 30 % y el 70 % son una convención del prototipo.
4. **Explicaciones lineales:** describen pesos del modelo, no causas. Por ejemplo, `urltoken` empuja hacia «legítimo»
   en `demo_predictions.json`.
5. **Gmail:** solo la bandeja de entrada de los últimos 7 días, como máximo 25 mensajes por ciclo y sin paginación;
   solo con el backend encendido; app de Google sin verificar (límite de 100 usuarios).
6. **Seguridad del prototipo:**
   - credenciales predeterminadas `admin`/`admin`;
   - token en `localStorage`, que no se puede revocar antes de caducar;
   - estado en memoria;
   - sin HTTPS;
   - SQLite sin claves foráneas;
   - el hash del modelo se guarda junto al propio modelo, así que no equivale a una firma.
7. **Sin despliegue ni integración continua.**

---

## 9. Dificultades y soluciones

Solo se incluyen dificultades con evidencia en el código, las pruebas o la documentación.

| # | Dificultad | Solución implementada | Evidencia |
|---|---|---|---|
| 1 | 533 filas con el texto `empty` etiquetadas en ambas clases y 577 duplicados exactos | Eliminar todas las copias contradictorias y conservar la primera de cada duplicado | `ml/dataset.py`, `dataset_report.json`, `docs/dataset.md` |
| 2 | Un texto de 17 036 692 caracteres | Truncar a 20 000 caracteres en `clean_text` | `ml/preprocessing.py` (`MAX_TEXT_CHARS`), `docs/dataset.md` |
| 3 | Riesgo de ejecutar código al cargar un `.joblib` (pickle) | Verificar el SHA-256 contra los metadatos antes de `joblib.load` | `ml/model_store.py`, `tests/test_model.py::test_tampered_model_is_rejected` |
| 4 | Falsos positivos en correos reales en español (Yape/BCP, avisos de Google), dominados por palabras vacías del español | Detector de idioma; los resultados no fiables no se etiquetan en Gmail ni exigen confirmación al enviar; relleno del idioma en análisis antiguos | `ml/language.py` (docstring), `database.py:_backfill_languages`, `tests/test_language.py`, `docs/informe_tecnico_hito2.md` §11 |
| 5 | Primera versión con contraseñas de aplicación de Gmail, demasiado complejas para usuarios no técnicos | Migración a OAuth 2.0 con PKCE y eliminación de la tabla antigua | `database.py` (comentario «Versión anterior: contraseñas de aplicación…», `DROP TABLE IF EXISTS mailbox_accounts`) |
| 6 | Bases de datos creadas con versiones anteriores del esquema | Migración ligera `_ADDED_COLUMNS` con `ALTER TABLE` y asignación al administrador de los datos sin usuario | `database.py`, `user_service.ensure_admin`, `tests/test_mailbox.py::test_init_db_migrates_old_database` |
| 7 | Error 403 de Google cuando la Gmail API no está habilitada en el proyecto | Traducir el error a un mensaje con el enlace directo para habilitarla | `google_client.py:_forbidden_message`, `tests/test_mailbox.py::test_gmail_api_disabled_shows_how_to_enable_it` |
| 8 | Google no siempre entrega `refresh_token`, y en modo prueba caduca a los 7 días | `prompt=consent` + `access_type=offline`; mensaje si falta; `needs_reauth` ante `invalid_grant` | `google_client.py`, `routers/mailbox.py`, `tests/test_mailbox.py::test_expired_permission_asks_to_reconnect` |
| 9 | Comprobar las credenciales OAuth sin intervención del usuario | Canjear un código ficticio e interpretar `invalid_grant` frente a `invalid_client` | `google_client.py:verify_client_credentials`, `tests/test_setup_compose.py` |
| 10 | Destinatarios repetidos en Para y CC | Deduplicación sin distinguir mayúsculas y eliminación de los CC ya presentes en Para | `schemas/compose.py`, `tests/test_setup_compose.py::test_duplicate_recipients_are_sent_once` |
| 11 | Inyección de cabeceras al enviar | Asunto sin saltos de línea y validación de direcciones | `schemas/compose.py`, `tests/test_setup_compose.py::test_send_validation` |
| 12 | Análisis guardados antes de existir el estudio de procedencia | Completar la procedencia en la siguiente sincronización sin reclasificar | `mailbox_service.py`, `tests/test_provenance.py::test_sync_backfills_provenance_of_old_analyses` |
| 13 | SQLite no guarda la zona horaria; las estadísticas diarias se desfasaban | Guardar en UTC sin `tzinfo` y agrupar con el `tz_offset` del navegador | `models/analysis.py:utc_now`, `stats_service.py` |
| 14 | Versiones recientes del entorno: sintaxis de Tailwind 4 y aviso de obsolescencia de `httpx` en Starlette | `@utility` en Tailwind 4; `httpx2` en las dependencias | `frontend/src/index.css`, `backend/requirements.txt`, `docs/informe_tecnico_hito2.md` §11 |
| 15 | Ventanas modales recortadas dentro de contenedores con animación (`transform`) | Renderizarlas con `createPortal` en `document.body` | Comentario en `frontend/src/components/ui.jsx` (Modal) |
| 16 | Capturas E2E tomadas antes de que terminaran las animaciones de Recharts | Esperar a que terminen las animaciones (`settleCharts`) | `frontend/scripts/e2e-ui.mjs`, `docs/informe_tecnico_hito2.md` §11 |

---

## 10. Actividades pendientes

**Modelo de IA**

1. Incorporar datos en **español** (y de phishing de credenciales) y reentrenar. Evaluar por separado por idioma
   (`docs/informe_tecnico_hito2.md` §12).
2. Calibrar las probabilidades (`CalibratedClassifierCV`) y ajustar el umbral con la curva precisión-recall.
3. Analizar los 62 errores de prueba (21 FP y 41 FN).
4. Búsqueda de hiperparámetros (`GridSearchCV`) dentro de la validación cruzada.
5. Evaluar si conviene incorporar al modelo características no textuales (remitente, autenticación, dominios de enlaces).
   Hoy solo se usan de forma heurística.
6. Registrar la retroalimentación del usuario («esto no es phishing») para reentrenar. No existe en el código.

**Backend y base de datos**

7. Declarar `ForeignKey` y `relationship()` y crear los índices `user_id` que faltan en la base migrada (sección 4.3).
   Valorar Alembic para las migraciones.
8. Paginación de `messages.list` y sincronización incremental (`historyId`) en Gmail.
9. Persistir los estados OAuth, el bloqueo de inicio de sesión y el último resultado de sincronización. Hoy viven en
   memoria.
10. Opción de cifrar o no guardar los cuerpos importados de Gmail; política de retención y borrado.
11. Revocación de sesiones, recuperación de contraseña, verificación del correo al registrarse y gestión de usuarios.
12. Restringir `/api/model/*` y la ruta `/modelo` a administradores, si se desea esa política.

**Interfaz**

13. Botón para borrar las credenciales de Google (`DELETE /api/setup/google` ya existe).
14. Exportar el historial y eliminar registros en bloque (`docs/informe_tecnico_hito2.md` §12).

**Calidad, despliegue y documentación**

15. Volver a ejecutar `npm run test:e2e` contra una base de datos temporal y regenerar las capturas con el nuevo diseño.
16. Actualizar `README.md`, `docs/vincular_gmail.md`, `.env.example` y `evidence/pytest_resultados.txt` (sección 8.4).
17. Integración continua (pytest + build + E2E).
18. Despliegue con HTTPS y cambio obligatorio de las credenciales `admin`/`admin`. Valorar una base de datos de servidor.
19. Solicitar la verificación de la app en Google si se supera el límite de 100 usuarios.

---

## 11. Evidencias recomendadas

Recomendación general: tome las capturas con una **base de datos temporal**, como hace la prueba E2E (`evidence/README.md`).
Si usa su cuenta real, **oculte o difumine** direcciones de correo, asuntos personales e identificadores. No capture
`backend/.env`, `backend/.secret_key`, el secreto del cliente de Google ni la consola del navegador con tokens.

| # | Evidencia | Qué capturar exactamente | Qué demuestra |
|---|---|---|---|
| 1 | Backend en ejecución | Terminal con `uvicorn app.main:app` mostrando «Modelo cargado: Regresión Logística» + navegador en `http://localhost:8000/api/health` con `model_loaded: true` | El modelo se carga verificado al iniciar |
| 2 | Swagger | `http://localhost:8000/docs` con la lista de endpoints desplegada | API REST implementada |
| 3 | Login | `/login` con «Continuar con Google» y las pestañas Iniciar sesión / Crear cuenta | Autenticación |
| 4 | Dashboard | `/` con los 4 indicadores (incluida «Precisión del modelo 98,2 %»), el gráfico de actividad, la dona y los análisis recientes | Interfaz funcionando con datos reales |
| 5 | Análisis de phishing | `/analizar` → «Ejemplo sospechoso» → «Analizar con IA»: resultado PHISHING, P = 94,4 %, riesgo alto, términos (`click`, `account`, `suspended`…) y panel de procedencia | Predicción real del modelo |
| 6 | Análisis legítimo | `/analizar` → «Ejemplo legítimo»: LEGÍTIMO, P = 1,0 %, riesgo bajo, términos (`meeting`, `project`…) | Clasificación correcta de un correo legítimo |
| 7 | Correo completo con cabeceras | Modo «Correo completo», un correo `.eml` con `Authentication-Results`: panel de procedencia con SPF/DKIM/DMARC, IP y país | Análisis forense complementario |
| 8 | Limitación del idioma | Analizar un correo en español: aviso «poco fiable» | Honestidad sobre la limitación |
| 9 | Historial | `/historial` con búsqueda («Thursday») y filtro «Phishing»; después el modal de detalle | Persistencia y consulta en SQLite |
| 10 | Estadísticas | `/estadisticas` en 30 días: evolución, distribución y niveles de riesgo | Agregaciones del backend |
| 11 | Modelo de IA | `/modelo`: metadatos (17 521 registros, 80/20), tabla comparativa NB frente a LR, matriz de confusión | Modelo entrenado y métricas |
| 12 | Métricas en archivo | `backend/trained_models/metrics.json` y `confusion_matrix.png` abiertos en el editor | Resultados no inventados |
| 13 | Entrenamiento | Terminal con `python -m scripts.train_model`, o `evidence/entrenamiento_log.txt` | Proceso de entrenamiento reproducible |
| 14 | Pruebas | Terminal con `python -m pytest -v` en `backend/` terminando en «142 passed» | Pruebas automatizadas |
| 15 | Vincular Gmail | Ventana «Vincular su cuenta de Gmail» → pantalla de consentimiento de Google con los permisos (sin datos personales visibles) → «¡Gmail vinculado!» | OAuth 2.0 |
| 16 | Sincronización | Configuración → `MailboxCard` → «Revisar ahora» con el resumen (descargados, analizados, phishing, etiquetados, poco fiables) | Análisis automático de Gmail |
| 17 | Etiqueta en Gmail | Gmail web con la etiqueta **PhishiGuard/Sospechoso** en el panel izquierdo y un correo etiquetado (asunto difuminado si es personal) | Etiquetado real |
| 18 | Historial de Gmail | `/historial` filtrado por origen «Gmail», con las insignias «Gmail» y «Poco fiable» | Integración con el historial |
| 19 | Redactar con aviso | `/redactar` con un texto de tipo phishing → «Revisar con IA» → aviso y casilla de confirmación → «Enviar de todos modos» habilitado | Revisión de IA antes de enviar |
| 20 | Envío correcto | Ventana verde «enviado» y la lista de últimos envíos | Envío con la Gmail API |

---

## 12. Diagramas

Todos los diagramas representan únicamente componentes que existen en el código.

### 12.1 Arquitectura general

```mermaid
flowchart LR
    U["Usuario<br/>(navegador)"]

    subgraph FE["Frontend · React 19 + Vite · :5173"]
        PAGES["pages/<br/>Dashboard, Analizar, Redactar,<br/>Historial, Estadísticas, Modelo,<br/>Configuración, Login"]
        HOOKS["hooks/<br/>useAuth, useAutoRefresh,<br/>useTheme, useSettings"]
        AX["services/api.js<br/>Axios + Bearer"]
        PAGES --> HOOKS
        PAGES --> AX
    end

    subgraph BE["Backend · FastAPI · :8000"]
        MAIN["main.py<br/>CORS, errores, lifespan"]
        DEP["dependencies.py<br/>require_user / require_admin"]
        RT["routers/<br/>health, auth, analyze, analyses,<br/>stats, model, mailbox, compose, setup"]
        SV["services/<br/>analysis, stats, email_parser,<br/>google_client, mailbox, compose,<br/>user, auth, setup, provenance"]
        ML["ml/<br/>PhishingPredictor, language,<br/>model_store (SHA-256)"]
        SYNC["Tarea periódica asyncio<br/>cada 5 min"]
        MAIN --> RT
        RT --> DEP
        RT --> SV
        SV --> ML
        SYNC --> SV
    end

    DB[("SQLite<br/>phishiguard.db")]
    ART[("trained_models/<br/>phishing_model.joblib<br/>metadata, metrics, PNG")]
    SCR["scripts/<br/>import, train, evaluate"]
    DS[("data/<br/>Phishing_Email.csv")]

    GOA["Google OAuth 2.0<br/>+ OpenID userinfo"]
    GM["Gmail API v1"]
    IPW["ipwho.is"]
    RDAP["rdap.org"]

    U --> PAGES
    AX -- "HTTP JSON" --> MAIN
    SV -- "SQLAlchemy" --> DB
    ML -- "carga verificada" --> ART
    DS --> SCR
    SCR --> ART
    SV -- "HTTPS urllib" --> GOA
    SV -- "HTTPS urllib" --> GM
    SV -- "IP / dominio" --> IPW
    SV -- "dominio" --> RDAP
    GOA -.->|"redirección del navegador a /api/mailbox/google/callback"| RT
```

### 12.2 Flujo de entrenamiento del modelo

```mermaid
flowchart TD
    A["data/raw/Phishing_Email.csv<br/>18 650 registros"] --> B["scripts/import_dataset.py<br/>ml/dataset.py: prepare_dataset"]
    B --> B1["Eliminar: 19 vacíos, 533 contradictorios,<br/>577 duplicados · normalizar etiquetas"]
    B1 --> C["data/processed/emails_clean.csv<br/>17 521 registros · dataset_report.json"]
    C --> D["scripts/train_model.py<br/>train_test_split 80/20 estratificado, random_state=42"]
    D --> E["Entrenamiento<br/>14 016"]
    D --> F["Prueba<br/>3 505 → test_split.csv"]

    E --> G1["Pipeline NB<br/>TF-IDF(clean_text) + MultinomialNB(alpha=0.1)"]
    E --> G2["Pipeline LR<br/>TF-IDF(clean_text) + LogisticRegression(C=10, liblinear)"]
    G1 --> H1["StratifiedKFold 5 · F1 = 0,9658"]
    G2 --> H2["StratifiedKFold 5 · F1 = 0,9781"]
    H1 --> I{"select_best<br/>mayor F1 de phishing<br/>si la diferencia es menor que 0,005 → mayor precisión"}
    H2 --> I
    I -->|"Regresión Logística"| J["fit con todo el entrenamiento"]
    J --> K["model_store.save_model<br/>phishing_model.joblib + SHA-256<br/>model_metadata.json · training_report.json"]
    K --> L["scripts/evaluate_model.py<br/>load_verified_model"]
    F --> L
    L --> M["metrics.json<br/>accuracy 0,9823 · F1 0,9761<br/>confusion_matrix.png"]
```

### 12.3 Flujo de análisis de un correo

```mermaid
flowchart TD
    A["AnalyzePage.jsx<br/>campos o correo completo"] --> B["POST /api/analyze<br/>Authorization: Bearer"]
    B --> C{"require_user<br/>token HMAC válido"}
    C -->|"no"| C1["401"]
    C -->|"sí"| D{"AnalyzeRequest<br/>validación Pydantic"}
    D -->|"error"| D1["422 sin reflejar la entrada"]
    D -->|"ok"| E{"¿raw_email?"}
    E -->|"sí"| F["email_parser<br/>parse_raw_email_with_message<br/>HTML → texto, sin adjuntos"]
    E -->|"no"| G
    F --> G["PhishingPredictor.predict"]

    subgraph PRED["ml/predictor.py"]
        G --> G1["build_model_input<br/>asunto + cuerpo"]
        G1 --> G2["TfidfVectorizer<br/>clean_text, 1-2 gramas"]
        G2 --> G3["LogisticRegression.predict_proba<br/>p = σ(wᵀx + b)"]
        G3 --> G4["p ≥ 0,5 → phishing<br/>riesgo: bajo / medio / alto"]
        G4 --> G5["Contribuciones xⱼ·wⱼ<br/>top 6 por clase"]
        G5 --> G6["detect_language → reliable"]
    end

    G6 --> H["provenance_service.build_provenance<br/>SPF/DKIM/DMARC, IP, dominio, enlaces, frases"]
    H --> I[("INSERT INTO analyses<br/>source = manual")]
    I --> J["201 AnalyzeResponse"]
    J --> K["ProbabilityMeter · ExplanationPanel<br/>ProvenancePanel"]
```

### 12.4 Diagrama entidad-relación

Las relaciones son **lógicas** (columna `user_id`), porque el esquema no declara restricciones `FOREIGN KEY`
(sección 4.3).

```mermaid
erDiagram
    USERS ||--o{ ANALYSES : "user_id (lógica)"
    USERS ||--o| GMAIL_ACCOUNTS : "user_id (lógica)"
    USERS ||--o{ SENT_MESSAGES : "user_id (lógica)"

    USERS {
        INTEGER id PK
        VARCHAR email UK "320, NOT NULL"
        VARCHAR name "120, NOT NULL"
        VARCHAR password_hash "300, scrypt, NULL"
        VARCHAR google_sub UK "100, NULL"
        BOOLEAN is_admin "NOT NULL"
        DATETIME created_at "NOT NULL"
    }

    ANALYSES {
        INTEGER id PK
        INTEGER user_id "referencia lógica a users.id"
        VARCHAR sender "320"
        VARCHAR subject "500"
        TEXT body "NULL si no se guarda"
        BOOLEAN body_stored
        INTEGER body_length
        VARCHAR result "phishing | legitimo"
        FLOAT phishing_probability
        VARCHAR risk_level "bajo | medio | alto"
        VARCHAR model_name "100"
        TEXT explanation "JSON"
        VARCHAR source "manual | gmail"
        VARCHAR message_id "500, deduplicación"
        VARCHAR language "en | es | otro | desconocido"
        TEXT provenance "JSON"
        DATETIME created_at
    }

    GMAIL_ACCOUNTS {
        INTEGER id PK
        INTEGER user_id "referencia lógica, una por usuario"
        VARCHAR email "320"
        TEXT encrypted_refresh_token "Fernet"
        BOOLEAN needs_reauth
        TEXT scopes
        DATETIME linked_at
    }

    SENT_MESSAGES {
        INTEGER id PK
        INTEGER user_id "referencia lógica a users.id"
        VARCHAR to_addresses "2000"
        VARCHAR subject "500"
        FLOAT phishing_probability
        VARCHAR risk_level "10"
        BOOLEAN risk_acknowledged
        VARCHAR gmail_message_id "100"
        DATETIME created_at
    }

    APP_SETTINGS {
        VARCHAR key PK "100"
        TEXT value "secreto cifrado con Fernet"
        DATETIME updated_at
    }
```

### 12.5 Secuencia de la integración con Gmail

```mermaid
sequenceDiagram
    actor U as Usuario
    participant FE as Frontend (React)
    participant API as Backend (FastAPI)
    participant G as Google OAuth 2.0
    participant GM as Gmail API v1
    participant DB as SQLite
    participant M as Modelo IA

    Note over U,M: 1. Vinculación (una vez por usuario)
    U->>FE: Pulsa «Vincular Gmail»
    FE->>API: POST /api/mailbox/google/start (Bearer)
    API->>API: OAuthStateStore.create: state + code_verifier (10 min)
    API-->>FE: authorization_url (scopes gmail.modify y gmail.send, PKCE S256)
    FE->>G: Redirección del navegador
    U->>G: Elige la cuenta, se verifica y concede los permisos
    G->>API: GET /api/mailbox/google/callback?code&state
    API->>API: consume(state) de un solo uso
    API->>G: POST /token (code + code_verifier)
    G-->>API: access_token, refresh_token, scope
    API->>GM: GET /profile
    GM-->>API: emailAddress
    API->>DB: INSERT gmail_accounts (refresh_token cifrado con Fernet)
    API-->>FE: 302 /configuracion?gmail=vinculado

    Note over U,M: 2. Sincronización (cada 5 min o POST /api/mailbox/sync)
    loop Por cada usuario con Gmail vinculado
        API->>DB: get_account y descifrar el refresh_token
        API->>G: POST /token (grant_type=refresh_token)
        G-->>API: access_token
        API->>GM: GET /messages?q=in:inbox newer_than:7d (máx. 25)
        GM-->>API: ids
        loop Por cada mensaje
            API->>GM: GET /messages/{id}?format=raw
            GM-->>API: RFC 822 en base64url
            API->>DB: ¿Message-ID ya analizado?
            alt Nuevo y cuerpo de al menos 10 caracteres
                API->>M: predict(asunto, cuerpo)
                M-->>API: resultado, p, riesgo, idioma, reliable
                API->>DB: INSERT analyses (source = gmail, procedencia)
                opt phishing y reliable y MAILBOX_APPLY_LABEL
                    API->>GM: GET/POST /labels (PhishiGuard/Sospechoso)
                    API->>GM: POST /messages/{id}/modify (addLabelIds)
                end
            else Ya analizado o vacío
                API->>API: skipped += 1
            end
        end
    end
    alt invalid_grant o 401
        API->>DB: UPDATE gmail_accounts SET needs_reauth = 1
        API-->>FE: Mensaje «volver a conectar»
    end
    FE->>API: GET /api/mailbox/status y /api/stats (cada 30 s)
    API-->>FE: Resumen de la última sincronización e indicadores
```

---

*Fin del reporte. Todas las cifras proceden de los archivos citados. Las que corresponden a la base de datos real son
recuentos agregados, obtenidos en modo de solo lectura el 04/11/2026.*
