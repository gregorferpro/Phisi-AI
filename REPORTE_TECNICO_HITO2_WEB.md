# REPORTE TÉCNICO DEL HITO 2 — PHISHIGUARD WEB

**PhishiGuard — Sistema Inteligente para la Detección de Correos Electrónicos Phishing mediante Inteligencia Artificial**

| Campo | Valor |
|---|---|
| Institución | Escuela Militar de Ingeniería (EMI) |
| Asignatura | Inteligencia Artificial · Proyecto Final |
| Entrega | Informe de avance — Hito 2 |
| Estudiante | Gregor Fernando Barrios Velásquez |
| Fecha de presentación | 5 de noviembre de 2026 |
| Fecha de la auditoría técnica | 4 de noviembre de 2026 (22:50 – 23:15, UTC-4) |
| Versión del software auditado | `0.2.0` (`phishiguard/backend/app/__init__.py`, `phishiguard/frontend/package.json`) |

---

## Nota metodológica (leer antes de usar el reporte)

1. **Objeto de la auditoría.** Se auditó la aplicación web contenida en la carpeta `phishiguard/`. Salvo que se indique otra cosa, **todas las rutas de archivo son relativas a `phishiguard/`**. La raíz del espacio de trabajo también contiene un prototipo anterior de escritorio en PyQt6 (`main.py`, `interfaz/`, `ia/`, `servicios/`, `dataset/mensajes.csv`, `modelo/modelo_phishing.joblib`, `database/phishguard.db`). Ese prototipo **no forma parte** de este reporte: el sistema web no hace ninguna referencia a esos archivos (se buscó en `backend/app` y `backend/scripts` sin encontrar coincidencias).
2. **Sin cambios en el proyecto.** No se modificó ni eliminó ningún archivo del sistema. El único archivo creado es este reporte.
3. **Origen de cada dato.** Cada cifra lleva una de estas marcas:
   - **[Guardado]**: proviene de un archivo generado por el sistema antes de la auditoría (JSON de entrenamiento, evidencias).
   - **[Auditoría]**: se obtuvo ejecutando código durante esta auditoría, en modo de solo lectura (sin escribir archivos ni en la base de datos).
   - **[BD real, solo lectura]**: es un recuento agregado de `backend/phishiguard.db`, abierta con `mode=ro`, sin leer el contenido de los correos ni las direcciones.
4. **Información sensible.** No se incluyen contraseñas, tokens OAuth, claves, secretos ni contenido o direcciones de correos reales. Los valores SHA-256 que aparecen son huellas de integridad de archivos, no credenciales.
5. **Control de versiones.** El proyecto **no es un repositorio git**, así que no hay historial de commits que citar. Las dificultades se respaldan con el código, los comentarios, las pruebas y la documentación existente.

---

## Índice

1. [Descripción general](#1-descripción-general)
2. [Tecnologías utilizadas](#2-tecnologías-utilizadas)
3. [Arquitectura general](#3-arquitectura-general)
4. [Dataset y preparación de datos](#4-dataset-y-preparación-de-datos)
5. [Modelo de Inteligencia Artificial](#5-modelo-de-inteligencia-artificial)
6. [Métricas del modelo](#6-métricas-del-modelo)
7. [Arquitectura de la base de datos](#7-arquitectura-de-la-base-de-datos)
8. [Desarrollo de los módulos](#8-desarrollo-de-los-módulos)
9. [Funcionamiento de la Gmail API](#9-funcionamiento-de-la-gmail-api)
10. [API REST](#10-api-rest)
11. [Pruebas realizadas](#11-pruebas-realizadas)
12. [Resultados preliminares](#12-resultados-preliminares)
13. [Dificultades y limitaciones](#13-dificultades-y-limitaciones)
14. [Actividades pendientes](#14-actividades-pendientes)
15. [Evidencias para el informe](#15-evidencias-para-el-informe)
16. [Diagramas obligatorios](#16-diagramas-obligatorios)
17. [Referencias técnicas](#17-referencias-técnicas)
18. [Verificación final](#18-verificación-final)

---

## 1. Descripción general

### 1.1 Nombre completo del proyecto

**PhishiGuard — Sistema Inteligente para la Detección de Correos Electrónicos Phishing mediante Inteligencia Artificial**
(`README.md`, `docs/informe_tecnico_hito2.md`).

### 1.2 Problema que pretende resolver

El phishing es una técnica de ingeniería social en la que un atacante suplanta a una entidad de confianza para que la
víctima entregue credenciales o datos financieros, o realice una acción perjudicial. El correo electrónico es uno de
sus principales vectores. Los usuarios reciben correos fraudulentos difíciles de distinguir de los legítimos, y las
reglas manuales (listas de palabras) son frágiles. Hace falta un clasificador que **aprenda patrones a partir de
ejemplos etiquetados** y presente su resultado como una **estimación probabilística**, no como una certeza
(`docs/informe_tecnico_hito2.md`, secciones 2 y 3).

### 1.3 Objetivo general

Implementar un prototipo funcional que entrene, evalúe y use un modelo real de clasificación de texto para detectar
correos phishing, integrado en una aplicación web con historial persistente y conexión con Gmail.

### 1.4 Objetivos específicos

Cada objetivo se acompaña del archivo que demuestra que está implementado:

| # | Objetivo específico | Archivo que lo respalda |
|---|---|---|
| OE1 | Importar y preparar un dataset público etiquetado, documentando los registros eliminados | `backend/app/ml/dataset.py`, `backend/scripts/import_dataset.py`, `backend/data/processed/dataset_report.json` |
| OE2 | Construir un Pipeline TF-IDF + clasificador sin fuga de información entre entrenamiento y prueba | `backend/app/ml/training.py`, `backend/app/ml/preprocessing.py` |
| OE3 | Comparar Multinomial Naive Bayes y Regresión Logística, y seleccionar con un criterio reproducible | `backend/scripts/train_model.py`, `backend/trained_models/training_report.json` |
| OE4 | Evaluar con accuracy, precision, recall, F1 y matriz de confusión | `backend/scripts/evaluate_model.py`, `backend/trained_models/metrics.json` |
| OE5 | Exponer el modelo con una API REST y guardar cada análisis en SQLite | `backend/app/main.py`, `backend/app/routers/`, `backend/app/models/` |
| OE6 | Construir una interfaz web con dashboard, análisis, historial, estadísticas y configuración | `frontend/src/pages/`, `frontend/src/layouts/AppLayout.jsx` |
| OE7 | Integrar Gmail (OAuth 2.0) para analizar y etiquetar correos y revisar los correos antes de enviarlos | `backend/app/services/google_client.py`, `mailbox_service.py`, `compose_service.py` |
| OE8 | Verificar el sistema con pruebas automatizadas y funcionales | `backend/tests/` (142 pruebas), `frontend/scripts/e2e-ui.mjs`, `frontend/scripts/check-api.mjs` |

### 1.5 Usuarios beneficiados

Según el modelo de usuarios implementado (`backend/app/models/user.py`, `backend/app/services/user_service.py`):

- **Usuario final:** cualquier persona que crea una cuenta con correo y contraseña o entra con «Continuar con Google». Analiza correos sospechosos, vincula su Gmail y revisa sus mensajes antes de enviarlos. Cada usuario ve únicamente sus propios datos (`tests/test_users.py::test_users_only_see_their_own_data`).
- **Administrador:** cuenta única definida por `ADMIN_USERNAME`/`ADMIN_PASSWORD`. Es el único que puede registrar las credenciales de Google Cloud (`backend/app/routers/setup.py`, `require_admin`).
- **Contexto académico:** el docente y el tribunal pueden comprobar el modelo, sus métricas y su funcionamiento en la propia interfaz (página `/modelo`).

### 1.6 Alcance del prototipo

- Aplicación **local**: frontend en `http://localhost:5173` y API en `http://localhost:8000` (`frontend/vite.config.js`, `backend/app/config.py`). No hay despliegue, HTTPS ni integración continua (no existen archivos para ello).
- **Clasificación binaria** del texto del correo (asunto + cuerpo): `phishing` o `legitimo`.
- El modelo se entrenó con un **dataset en inglés**. Para otros idiomas el sistema avisa de que el resultado es «poco fiable» (`backend/app/ml/language.py`).
- Integración con **Gmail** (no con otros proveedores de correo).
- **Base de datos SQLite** local.

### 1.7 Funcionalidades actuales y estado de desarrollo

| Funcionalidad | Estado | Respaldo |
|---|---|---|
| Inicio de sesión (administrador, registro y «Continuar con Google») | Funcional | `routers/auth.py`, `tests/test_auth.py`, `tests/test_users.py` |
| Análisis manual de correos con el modelo de IA | Funcional | `routers/analyze.py`, `tests/test_analyze.py` |
| Explicación por términos y aviso de idioma | Funcional | `ml/predictor.py`, `ml/language.py` |
| Análisis de procedencia (SPF/DKIM/DMARC, IP de origen, dominio) | Funcional; **heurístico, no es IA** | `services/provenance_service.py`, `tests/test_provenance.py` |
| Historial (buscar, filtrar, ver detalle, eliminar) | Funcional | `routers/analyses.py`, `tests/test_history_and_stats.py` |
| Estadísticas y dashboard | Funcional | `services/stats_service.py`, `pages/DashboardPage.jsx`, `pages/StatisticsPage.jsx` |
| Información y métricas del modelo | Funcional | `routers/model.py`, `pages/ModelPage.jsx` |
| Vinculación de Gmail con OAuth 2.0 | Funcional | `routers/mailbox.py`, `tests/test_mailbox.py`; hay 1 cuenta vinculada [BD real, solo lectura] |
| Sincronización y etiquetado de Gmail | Funcional, con limitaciones (sección 9) | `services/mailbox_service.py`; 28 análisis con origen Gmail [BD real, solo lectura] |
| Redactar y enviar con revisión de la IA | Funcional (revisión y envío; **no genera texto**) | `services/compose_service.py`; 3 envíos [BD real, solo lectura] |
| Configuración (Gmail, tema, privacidad, visualización) | Funcional; las preferencias son locales del navegador | `pages/SettingsPage.jsx`, `hooks/useSettings.jsx` |
| Asistente de configuración inicial de Google | Funcional | `components/SetupWizard.jsx`, `routers/setup.py` |
| Borrar las credenciales de Google desde la interfaz | **Parcial**: el endpoint existe, pero no hay botón | `routers/setup.py`; `api.deleteGoogleCredentials` no se usa en ningún componente |
| Despliegue, HTTPS e integración continua | **Pendiente** | No existen archivos para ello |
| Reentrenamiento con datos en español | **Pendiente** | `docs/informe_tecnico_hito2.md` §12 |

### 1.8 Cómo ayuda PhishiGuard a identificar correos fraudulentos

PhishiGuard combina dos tipos de análisis, que deben diferenciarse con claridad:

1. **Inteligencia Artificial (aprendizaje automático supervisado).**
   - Una Regresión Logística entrenada con 14 016 correos etiquetados estima $P(\text{phishing})$ a partir de las palabras y pares de palabras del asunto y el cuerpo (TF-IDF).
   - Ese modelo decide la clasificación (umbral de 0,5) y el nivel de riesgo, y muestra qué términos empujaron la decisión (`backend/app/ml/predictor.py`).
2. **Reglas heurísticas complementarias (no aprendidas).**
   - Revisan señales técnicas del mensaje: autenticación SPF/DKIM/DMARC, IP del servidor de origen, antigüedad del dominio, dominios que imitan marcas y frases típicas de estafa (`backend/app/services/provenance_service.py`).
   - También detectan el idioma para advertir cuándo el modelo no es fiable (`backend/app/ml/language.py`).

El usuario ve ambos resultados: la **clasificación del modelo** y el **veredicto de procedencia**. Con Gmail vinculado,
los correos que el modelo clasifica como phishing (y cuyo idioma es fiable) reciben la etiqueta
`PhishiGuard/Sospechoso` en su bandeja (`backend/app/services/mailbox_service.py`).

---

## 2. Tecnologías utilizadas

Las versiones **declaradas** provienen de `backend/requirements.txt` y `frontend/package.json`. Las **instaladas** se
verificaron [Auditoría] con `importlib.metadata` dentro de `backend/.venv` y con `npm ls --depth=0` en `frontend/`.

### 2.1 Backend e Inteligencia Artificial

| Tecnología | Versión instalada (declarada) | Función en el sistema | Dónde se utiliza |
|---|---|---|---|
| Python | 3.14.4 (≥ 3.11 según `README.md`) | Lenguaje del backend, el entrenamiento y las pruebas | `backend/` |
| FastAPI | 0.162.0 (≥ 0.115) | Framework de la API REST, inyección de dependencias, OpenAPI/Swagger | `backend/app/main.py`, `backend/app/routers/*.py`, `backend/app/dependencies.py` |
| Starlette | 1.10.0 (dependencia de FastAPI) | CORS (`CORSMiddleware`), `RedirectResponse`, `FileResponse` | `backend/app/main.py`, `routers/mailbox.py`, `routers/model.py` |
| Uvicorn | 0.54.0 (≥ 0.30) | Servidor ASGI (`uvicorn app.main:app`) | `backend/app/main.py` (docstring), `README.md` |
| Pydantic | 2.14.1 (≥ 2.7) | Validación de peticiones y respuestas | `backend/app/schemas/*.py` |
| SQLAlchemy | 2.1.6 (≥ 2.0) | ORM declarativo y consultas | `backend/app/database.py`, `backend/app/models/*.py`, `backend/app/services/*.py` |
| SQLite 3 | (motor incluido en Python) | Base de datos `backend/phishiguard.db` | `backend/app/config.py` (`database_url`) |
| scikit-learn | 1.9.1 (≥ 1.5) | `Pipeline`, `TfidfVectorizer`, `LogisticRegression`, `MultinomialNB`, validación cruzada y métricas | `backend/app/ml/training.py`, `evaluation.py`, `predictor.py`, `backend/scripts/train_model.py` |
| pandas | 3.1.0 (≥ 2.2) | Lectura y limpieza del CSV, división de datos | `backend/app/ml/dataset.py`, `backend/scripts/train_model.py`, `evaluate_model.py` |
| NumPy | 2.5.4 (≥ 1.26) | Cálculo de contribuciones por término y matriz de confusión | `backend/app/ml/predictor.py`, `backend/app/ml/evaluation.py` |
| joblib | 1.6.0 (≥ 1.4) | Serialización del Pipeline entrenado (`compress=3`) | `backend/app/ml/model_store.py` |
| matplotlib | 3.11.2 (≥ 3.8) | Imagen `confusion_matrix.png` (backend `Agg`) | `backend/app/ml/evaluation.py` |
| cryptography (Fernet) | 50.0.2 (≥ 43) | Cifrado del refresh token de Google y del secreto del cliente; generación de `SECRET_KEY` | `backend/app/config.py`, `services/mailbox_account_service.py`, `services/setup_service.py` |
| python-dotenv | 1.2.4 (≥ 1.0) | Carga opcional de `backend/.env` | `backend/app/config.py` |
| `hashlib`, `hmac` (biblioteca estándar) | — | Hash scrypt de contraseñas, firma HMAC-SHA256 de sesiones, SHA-256 del modelo, PKCE S256 | `services/user_service.py`, `services/auth_service.py`, `ml/model_store.py`, `services/google_client.py` |
| `email`, `urllib` (biblioteca estándar) | — | Análisis MIME de correos y llamadas HTTPS a Google, Gmail, ipwho.is y RDAP | `services/email_parser.py`, `services/google_client.py`, `services/provenance_service.py` |
| pytest | 9.2.0 (≥ 8.0) | Pruebas automatizadas | `backend/tests/`, `backend/pytest.ini` |
| httpx2 | 2.16.0 | Cliente HTTP que usa el `TestClient` de FastAPI | `backend/requirements.txt`, `backend/tests/` |

### 2.2 Frontend

| Tecnología | Versión instalada (declarada) | Función en el sistema | Dónde se utiliza |
|---|---|---|---|
| JavaScript (ES Modules) y JSX | — (no se usa TypeScript: no existen archivos `.ts`/`.tsx` ni `tsconfig`) | Lenguaje de la interfaz | `frontend/src/**/*.jsx`, `*.js` |
| Node.js | 24.18.0 (≥ 20 según `README.md`) | Entorno de desarrollo y de scripts | `frontend/scripts/*.mjs` |
| React / React DOM | 19.3.1 (^19.3.1) | Biblioteca de interfaz de usuario | `frontend/src/main.jsx`, `App.jsx`, `pages/`, `components/` |
| Vite | 8.3.5 (^8.3.5) | Servidor de desarrollo y compilación | `frontend/vite.config.js`, `package.json` |
| @vitejs/plugin-react | 6.1.2 | Soporte de JSX en Vite | `frontend/vite.config.js` |
| Tailwind CSS (+ @tailwindcss/vite) | 4.3.3 (^4.3.3) | Estilos con utilidades propias (`glass`, `field`, `btn-*`) y modo oscuro | `frontend/src/index.css`, `vite.config.js` |
| react-router-dom | 7.18.5 (^7.18.5) | Rutas protegidas y navegación | `frontend/src/App.jsx`, `layouts/AppLayout.jsx` |
| Axios | 1.21.0 (^1.21.0) | Cliente HTTP con interceptor Bearer | `frontend/src/services/api.js` |
| Recharts | 3.10.1 (^3.10.1) | Gráficas de área, dona y barras | `frontend/src/components/charts.jsx` |
| lucide-react | 1.63.0 (^1.63.0) | Iconografía | `frontend/src/pages/*.jsx`, `components/*.jsx` |
| playwright-core | 1.64.1 (^1.64.1) | Prueba E2E automatizada en Microsoft Edge | `frontend/scripts/e2e-ui.mjs` |

### 2.3 Servicios externos y protocolos

| Tecnología | Función | Dónde se utiliza |
|---|---|---|
| OAuth 2.0 (código de autorización + PKCE S256) | Inicio de sesión con Google y vinculación de Gmail | `backend/app/services/google_client.py` (`AUTH_URL`, `TOKEN_URL`, `REVOKE_URL`, `new_pkce_pair`) |
| OpenID Connect `userinfo` | Nombre y correo al «Continuar con Google» | `google_client.py` (`USERINFO_URL`) |
| Gmail API REST v1 | Perfil, listado, lectura en formato *raw*, etiquetas y envío | `google_client.py` (`GmailApi`) |
| ipwho.is | Ubicación aproximada de la IP del servidor de origen | `services/provenance_service.py` (`Lookups.ip_location`) |
| RDAP (rdap.org) | Fecha de registro del dominio del remitente | `services/provenance_service.py` (`Lookups.domain_age_days`) |

No se usan SDK de Google (`google-api-python-client`, `google-auth`): las llamadas se hacen con `urllib`
(`google_client.py`, docstring: «solo biblioteca estándar»).

---

## 3. Arquitectura general

### 3.1 Componentes

| # | Componente | Implementación real | Archivos principales |
|---|---|---|---|
| 1 | Frontend | SPA en React 19 servida por Vite en el puerto 5173 | `frontend/src/main.jsx`, `App.jsx`, `layouts/AppLayout.jsx`, `pages/`, `components/` |
| 2 | Backend | Aplicación FastAPI creada por la fábrica `create_app(settings)` | `backend/app/main.py`, `config.py`, `dependencies.py` |
| 3 | API REST | 25 endpoints bajo `/api` (sección 10), con Swagger en `/docs` | `backend/app/routers/*.py`, `backend/app/schemas/*.py` |
| 4 | Modelo de IA | `Pipeline(TfidfVectorizer → LogisticRegression)` cargado una sola vez al iniciar | `backend/app/ml/predictor.py`, `model_store.py`, `services/model_service.py` |
| 5 | Base de datos | SQLite + SQLAlchemy 2, con cinco tablas | `backend/app/database.py`, `backend/app/models/*.py`, `backend/phishiguard.db` |
| 6 | Integración Gmail | OAuth 2.0 + Gmail API REST; tarea periódica `asyncio` cada 5 minutos | `services/google_client.py`, `services/mailbox_service.py`, `routers/mailbox.py`, `main.py` |
| 7 | Servicios internos | Análisis, historial, estadísticas, parser de correos, procedencia, usuarios, sesiones, envío, configuración | `backend/app/services/*.py` |
| 8 | Almacenamiento de modelos | `.joblib` + metadatos con SHA-256 + métricas + imagen | `backend/trained_models/` |
| — | Proceso fuera de línea | Scripts de descarga, importación, entrenamiento, evaluación y demostración | `backend/scripts/*.py` |

### 3.2 Comunicación entre componentes

| Origen → destino | Mecanismo | Seguridad |
|---|---|---|
| Navegador → Frontend | HTTP a Vite (`:5173`) | — |
| Frontend → API | HTTP REST con JSON mediante Axios (`frontend/src/services/api.js`). La matriz de confusión se pide como *blob* | Cabecera `Authorization: Bearer <token>`; si responde 401, se cierra la sesión |
| API → Servicios → ORM | Llamadas Python; una sesión de base de datos por petición (`database.get_db`) | Todas las consultas se filtran por el `user_id` de la sesión |
| API → Modelo | Llamada en proceso a `PhishingPredictor.predict()` (`dependencies.get_predictor`) | El modelo se carga solo si su SHA-256 es válido |
| API → Google y Gmail | HTTPS con `urllib` (`google_client.urllib_transport`), tiempo límite de 30 s | `client_secret` + PKCE; `access_token` Bearer |
| Google → API | Redirección del navegador a `GET /api/mailbox/google/callback` | `state` de un solo uso (10 min) + `code_verifier` |
| API → Frontend (tras OAuth) | Redirección 302/307 a `FRONTEND_URL`; el token de inicio de sesión va en el fragmento `#token=…` | El fragmento no se envía a ningún servidor |
| API → ipwho.is / RDAP | HTTPS GET con tiempo límite de 4 s y caché en memoria | Solo se envían la IP y el dominio, nunca el contenido |
| Scripts → `trained_models/` | Escritura de `.joblib` y JSON | El backend verifica el hash al cargar |

Comportamiento transversal (`backend/app/main.py`):

- CORS limitado a `CORS_ORIGINS`, a los métodos GET, POST y DELETE, y a las cabeceras `Content-Type` y `Authorization`.
- El error 422 no refleja el valor recibido; el 500 devuelve un mensaje genérico.
- Los routers públicos son `health`, `auth` y `mailbox.public_router`; los demás exigen `require_user`.

El diagrama de arquitectura es el **16.1**.

### 3.3 Carpetas principales y su responsabilidad

| Carpeta | Responsabilidad |
|---|---|
| `backend/app/` | Código de la API |
| `backend/app/routers/` | Endpoints HTTP: `health`, `auth`, `analyze`, `analyses`, `stats`, `model`, `mailbox`, `compose`, `setup` |
| `backend/app/schemas/` | Contratos Pydantic de entrada y salida |
| `backend/app/services/` | Lógica de negocio e integraciones externas |
| `backend/app/models/` | Tablas ORM: `users`, `analyses`, `gmail_accounts`, `sent_messages`, `app_settings` |
| `backend/app/ml/` | Preprocesamiento, dataset, entrenamiento, evaluación, almacenamiento, predicción e idioma |
| `backend/scripts/` | Comandos fuera de línea: `download_dataset`, `import_dataset`, `train_model`, `evaluate_model`, `demo_predictions`, `limitations_check` |
| `backend/data/` | `raw/` (CSV original), `processed/` (dataset limpio, partición de prueba, informe), `demo/` (2 correos sintéticos) |
| `backend/trained_models/` | Modelo entrenado y sus artefactos |
| `backend/tests/` | 11 archivos de pruebas + `conftest.py` |
| `frontend/src/pages/` | Pantallas: Login, GoogleAuthCallback, Dashboard, Analyze, Compose, History, Statistics, Model, Settings, NotFound |
| `frontend/src/components/` | Componentes reutilizables (tablas, gráficas, paneles, modales, asistente) |
| `frontend/src/hooks/` | Estado global y utilidades: `useAuth`, `useTheme`, `useSettings`, `useApiStatus`, `useAsync`, `useAutoRefresh`, `useDebounce`, `useSetupWizard` |
| `frontend/src/services/` | Cliente Axios (`api.js`) |
| `frontend/scripts/` | `check-api.mjs` (conexión) y `e2e-ui.mjs` (prueba en navegador) |
| `docs/` | Informe previo, guion de demostración, dataset y guía de Gmail |
| `evidence/` | Salidas reales de scripts y pruebas, y capturas de pantalla |

---

## 4. Dataset y preparación de datos

### 4.1 Dataset utilizado por el sistema web

El sistema web usa **un único dataset y un único modelo**: el Pipeline guardado en `backend/trained_models/`, cuyo
directorio se configura con `Settings.model_dir` en `backend/app/config.py`. El dataset `dataset/mensajes.csv` y el
modelo `modelo/*.joblib` de la raíz pertenecen al prototipo de escritorio y no se usan en la web (nota metodológica).

| Campo | Valor | Fuente |
|---|---|---|
| Nombre | Phishing Email Detection (`Phishing_Email.csv`) | `backend/data/processed/dataset_report.json` [Guardado] |
| Autor y publicación original | Usuario «Cyber Cop» (`subhajournal`), Kaggle | `dataset_report.json`, `backend/scripts/paths.py` |
| URL original | <https://www.kaggle.com/datasets/subhajournal/phishingemails> | `scripts/paths.py` |
| URL de descarga usada | Espejo de Hugging Face `zefang-liu/phishing-email-dataset` | `scripts/paths.py`, `scripts/download_dataset.py` |
| Licencia | GNU LGPL 3.0 según la ficha del espejo; **no verificada en Kaggle** porque requiere iniciar sesión | `docs/dataset.md` |
| Idioma | Inglés | `dataset_report.json` |
| Formato | CSV UTF-8 (52 034 604 bytes) | `backend/data/raw/Phishing_Email.csv` |
| Integridad | SHA-256 `18ef4fff…7e153b97`; el valor recalculado **coincide** con el registrado | [Auditoría] |

### 4.2 Columnas, clases y registros

**Columnas originales** [Auditoría, lectura del CSV]:

- `Unnamed: 0`: índice, no se usa.
- `Email Text`: texto del correo; se convierte en la columna `text`.
- `Email Type`: etiqueta; se convierte en la columna `label`.

**Clases originales:** `Safe Email` (11 322) y `Phishing Email` (7 328). **No hay otras clases**.

| Indicador | Valor | Origen |
|---|---:|---|
| Registros originales | 18 650 | [Auditoría] = [Guardado] |
| Valores nulos en `Email Text` | 16 | [Auditoría] |
| Textos vacíos o solo con espacios | 3 | [Auditoría] |
| Valores nulos en `Email Type` | 0 | [Auditoría] |
| Filas con el texto literal `empty` (marcador de correo sin contenido, con ambas etiquetas) | 533 | [Auditoría] = [Guardado] |

**Limpieza** (`backend/app/ml/dataset.py:prepare_dataset`, recuentos de `dataset_report.json` [Guardado]):

| Paso | Registros eliminados |
|---|---:|
| Texto nulo o vacío (16 nulos + 3 vacíos) | 19 |
| Etiqueta no reconocida | 0 |
| Textos idénticos con etiquetas contradictorias (se eliminan **todas** sus copias) | 533 |
| Duplicados exactos (se conserva la primera aparición) | 577 |
| **Total eliminado** | **1 129** |

**Dataset final** (`backend/data/processed/emails_clean.csv`), 17 521 registros. Se verificó [Auditoría] que no
contiene nulos ni duplicados.

| Clase | Etiqueta | Registros | % |
|---|---|---:|---:|
| Legítimo | 0 | 10 978 | 62,66 % |
| Phishing | 1 | 6 543 | 37,34 % |

Longitud del texto en caracteres [Guardado]: mínimo 4, mediana 915, media 2 863,2, máximo 17 036 692.

**División entrenamiento/prueba** (`backend/scripts/train_model.py`): `train_test_split(test_size=0.2,
stratify=label, random_state=42)`.

| Conjunto | Total | Legítimos | Phishing | Origen |
|---|---:|---:|---:|---|
| Entrenamiento | 14 016 | 8 782 | 5 234 | [Guardado] `model_metadata.json` |
| Prueba (`data/processed/test_split.csv`) | 3 505 | 2 196 | 1 309 | [Guardado] y [Auditoría] |

**Observación sobre la etiqueta.** `scripts/limitations_check.py` toma una muestra aleatoria de 10 correos de la
clase phishing (`random_state=42`, `evidence/limitaciones.json` [Guardado]). En ella hay 8 de publicidad no solicitada,
1 de texto aleatorio típico del spam y 1 de fraude de pago por adelantado. Por tanto, la clase positiva representa
**correo malicioso o no deseado** en sentido amplio, no solo robo de credenciales (`docs/dataset.md`).

### 4.3 Preprocesamiento realmente implementado

| Técnica | ¿Implementada? | Detalle | Archivo |
|---|---|---|---|
| Preparación de etiquetas | Sí | `normalize_label`. A **1** se asignan: `phishing email`, `phishing`, `malicious`, `fraud`, `1`. A **0** se asignan: `safe email`, `safe`, `legitimate`, `legitimo`, `legítimo`, `ham`, `0`. El resto se descarta | `ml/dataset.py` |
| Truncado | Sí | Primeros 20 000 caracteres (`MAX_TEXT_CHARS`) | `ml/preprocessing.py` |
| Decodificación HTML | Sí | `html.unescape` y eliminación de etiquetas `<…>` | `ml/preprocessing.py` |
| Normalización | Sí | Conversión a minúsculas y compactación de espacios | `ml/preprocessing.py` |
| Tratamiento de URL | Sí | `https?://…` o `www.…` se sustituye por el token `urltoken` | `ml/preprocessing.py` (`_URL`) |
| Correos y números | Sí | Las direcciones se sustituyen por `emailtoken` y los números por `numtoken` | `ml/preprocessing.py` |
| Eliminación de caracteres | Sí | Se elimina todo lo que no sea `[a-z0-9áéíóúñü\s]` | `ml/preprocessing.py` (`_NON_WORD`) |
| Palabras vacías | Sí | Lista `stop_words="english"` de scikit-learn | `ml/training.py` |
| Tokenización | Sí, la del `TfidfVectorizer` | Patrón por defecto `(?u)\b\w\w+\b` (tokens de 2 o más caracteres) y n-gramas `(1, 2)` | `ml/training.py` (patrón por defecto de scikit-learn) |
| Vectorización | Sí | TF-IDF (sección 5.4) | `ml/training.py` |
| Lematización o *stemming* | **No** | No existe en el código | — |
| Entrada del modelo | Sí | `asunto + "\n" + cuerpo`; el remitente **no** se usa porque el dataset no lo contiene | `ml/preprocessing.py:build_model_input` |

`clean_text` es el `preprocessor` del `TfidfVectorizer` dentro del Pipeline. Por eso el mismo preprocesamiento se
aplica al entrenar, al evaluar y al predecir (docstring de `preprocessing.py`).

**Ejemplo verificado por prueba** (`tests/test_ml_pipeline.py::test_clean_text_normalizes_content`):

- Entrada: `<p>URGENT!</p> Visit https://evil.example/login or mail me@x.com &amp; pay 1,000 now`
- Salida: `urgent visit urltoken or mail emailtoken pay numtoken now`

### 4.4 Diagrama del procesamiento de datos

```mermaid
flowchart TD
    A["Phishing_Email.csv<br/>18 650 filas · 3 columnas"] --> B["read_csv<br/>utf-8, encoding_errors=replace"]
    B --> C["detect_column<br/>Email Text → text · Email Type → label"]
    C --> D["Eliminar texto nulo o vacío<br/>−19"]
    D --> E["normalize_label<br/>Safe Email → 0 · Phishing Email → 1<br/>etiquetas desconocidas −0"]
    E --> F["Eliminar textos con etiquetas contradictorias<br/>marcador empty −533"]
    F --> G["Eliminar duplicados exactos<br/>−577"]
    G --> H["emails_clean.csv<br/>17 521 · 10 978 legítimos / 6 543 phishing"]
    H --> I["train_test_split 80/20<br/>estratificado, random_state=42"]
    I --> J["Entrenamiento 14 016"]
    I --> K["Prueba 3 505<br/>test_split.csv"]
    J --> L["clean_text dentro del Pipeline<br/>truncar 20 000 · HTML · minúsculas<br/>urltoken · emailtoken · numtoken<br/>quitar símbolos"]
    L --> M["TfidfVectorizer<br/>stop words en inglés · 1-2 gramas<br/>min_df=2 · max_df=0,95 · 50 000 términos"]
```

---

## 5. Modelo de Inteligencia Artificial

### 5.1 Identificación

| Aspecto | Valor | Fuente |
|---|---|---|
| Tipo de aprendizaje | **Supervisado**, clasificación binaria de texto | `ml/training.py`, `ml/__init__.py` (`LABEL_PHISHING = 1`, `LABEL_LEGITIMATE = 0`) |
| Algoritmo principal (en producción) | **Regresión Logística** (`LogisticRegression`) | `backend/trained_models/model_metadata.json` [Guardado] |
| Algoritmos comparados | Multinomial Naive Bayes (`MultinomialNB(alpha=0.1)`) y Regresión Logística | `ml/training.py:build_pipelines` |
| Características | Vector TF-IDF de 50 000 unigramas y bigramas del asunto y el cuerpo | `model_metadata.json` (`vocabulary_size: 50000`) |
| Biblioteca | scikit-learn 1.9.1 | [Auditoría] |
| Archivo del modelo | `backend/trained_models/phishing_model.joblib` (958 756 bytes); SHA-256 `f8198cdc…3fccb` **verificado** | [Guardado] + [Auditoría] |
| Fecha de entrenamiento | 2026-10-28 15:32:07 UTC | `model_metadata.json` |

**Parámetros del vectorizador** (`model_metadata.json` → `vectorizer_params`):

| Parámetro | Valor |
|---|---|
| `ngram_range` | (1, 2) |
| `min_df` | 2 |
| `max_df` | 0,95 |
| `max_features` | 50 000 |
| `sublinear_tf` | `true` |
| `stop_words` | `"english"` |
| `preprocessor` | `clean_text` |

**Parámetros del clasificador** (`model_metadata.json` → `classifier_params`):

| Parámetro | Valor |
|---|---|
| `C` | 10 |
| `solver` | `liblinear` |
| `max_iter` | 2000 |
| `random_state` | 42 |
| `class_weight` | `null` |
| `fit_intercept` | `true` |
| `intercept_scaling` | 1 |
| `l1_ratio` | 0,0 (regularización L2) |
| `tol` | 0,0001 |

**Modelo entrenado** [Auditoría, inspección del objeto cargado]: `coef_` tiene forma (1, 50 000), el intercepto
$b = 0{,}0784$ y las clases son `[0, 1]`.

### 5.2 Proceso de entrenamiento

Proceso implementado en `backend/scripts/train_model.py` y `backend/app/ml/training.py`:

1. Lee `emails_clean.csv` y lo divide 80/20 de forma estratificada (`random_state=42`). Guarda la parte de prueba en `test_split.csv`.
2. Para cada Pipeline ejecuta una **validación cruzada estratificada de 5 particiones** (`StratifiedKFold(shuffle=True, random_state=42)`), **solo con los datos de entrenamiento**. Las métricas son accuracy, precision, recall y F1 de la clase phishing. El Pipeline se vuelve a ajustar en cada partición, de modo que el vocabulario TF-IDF no filtra información de la partición de validación.
3. Ajusta cada Pipeline con todo el conjunto de entrenamiento y lo evalúa en prueba, solo a título informativo.
4. **Selección** (`select_best`): gana el mayor F1 medio de phishing en validación cruzada. Si la diferencia con el segundo es menor que 0,005, se elige el de mayor precisión. El conjunto de prueba no interviene en la elección.
5. `save_model`: hace `joblib.dump(compress=3)` y escribe `model_metadata.json` con el SHA-256.
6. Escribe `training_report.json` y ejecuta `evaluate_model.main`, que produce `metrics.json` y `confusion_matrix.png`.

Resultado [Guardado] (`training_report.json`): la Regresión Logística se seleccionó por su «Mayor F1 de phishing en
validación cruzada (0.9781)», frente a 0,9658 de Naive Bayes. La diferencia, 0,0123, supera la tolerancia de 0,005.

### 5.3 Fundamento matemático

**a) TF-IDF** (implementación de scikit-learn con `smooth_idf=True` por defecto, `sublinear_tf=True` y normalización L2).

Peso del término $t$ en el documento $d$:

$$
\mathrm{tf}(t,d) = 1 + \ln f_{t,d} \quad (\text{si } f_{t,d} > 0)
$$

$$
\mathrm{idf}(t) = \ln\frac{1 + n}{1 + \mathrm{df}(t)} + 1
$$

$$
w_{t,d} = \mathrm{tf}(t,d)\cdot \mathrm{idf}(t), \qquad x_d = \frac{w_d}{\lVert w_d \rVert_2}
$$

Donde:

- $f_{t,d}$ es la frecuencia del término en el documento;
- $n$ es el número de documentos de entrenamiento;
- $\mathrm{df}(t)$ es el número de documentos que contienen $t$.

**b) Regresión Logística binaria** (modelo seleccionado). Para un correo representado por $x \in \mathbb{R}^{50\,000}$:

$$
P(\text{phishing}\mid x) = \sigma(w^\top x + b) = \frac{1}{1 + e^{-(w^\top x + b)}}
$$

El *solver* `liblinear` con penalización L2 minimiza la función de coste

$$
\min_{w,b}\; \frac{1}{2}\lVert w\rVert_2^2 \;+\; C \sum_{i=1}^{N} \ln\!\left(1 + e^{-y_i (w^\top x_i + b)}\right),
\qquad y_i \in \{-1, +1\},\; C = 10
$$

Un $C$ alto implica una regularización débil. Con `liblinear`, el intercepto también se regulariza
(`intercept_scaling = 1`), según la documentación de scikit-learn.

**c) Regla de decisión y nivel de riesgo** (`backend/app/ml/predictor.py`):

$$
\hat{y} = \begin{cases}\text{phishing} & p \ge 0{,}5\\ \text{legítimo} & p < 0{,}5\end{cases}
\qquad
\text{riesgo} = \begin{cases}\text{bajo} & p < 0{,}30\\ \text{medio} & 0{,}30 \le p < 0{,}70\\ \text{alto} & p \ge 0{,}70\end{cases}
$$

**d) Explicación por términos** (`PhishingPredictor._term_weights` y `predict`). La contribución del término $j$
presente en el correo es $c_j = x_j \cdot w_j$, es decir, uno de los sumandos de $w^\top x$. Se muestran los 6
términos con mayor $c_j > 0$ (empujan hacia phishing) y los 6 con menor $c_j < 0$ (empujan hacia legítimo).

**e) Multinomial Naive Bayes** (modelo comparado). Con suavizado de Laplace/Lidstone $\alpha = 0{,}1$:

$$
P(c\mid x) \propto P(c)\prod_{t} \theta_{c,t}^{\,x_t},
\qquad
\theta_{c,t} = \frac{N_{c,t} + \alpha}{N_c + \alpha\,|V|}
$$

En este proyecto, $x_t$ son valores TF-IDF (no conteos enteros), que `MultinomialNB` admite. Para la explicación
se usa $\ln\theta_{\text{phishing},t} - \ln\theta_{\text{legítimo},t}$.

**f) Coeficientes aprendidos** [Auditoría, inspección del modelo cargado]:

| Mayor peso hacia **phishing** | $w_j$ | | Mayor peso hacia **legítimo** | $w_j$ |
|---|---:|---|---|---:|
| `click` | 9,751 | | `enron` | −13,612 |
| `http` | 7,541 | | `wrote` | −10,232 |
| `remove` | 6,556 | | `urltoken` | −9,155 |
| `free` | 6,029 | | `thanks` | −8,945 |
| `money` | 5,715 | | `language` | −7,503 |
| `life` | 5,401 | | `university` | −6,790 |
| `site` | 5,175 | | `attached` | −6,600 |
| `email` | 5,169 | | `vince` | −6,570 |
| `offer` | 4,559 | | `linguistics` | −6,152 |
| `viagra` | 4,436 | | `edu` | −6,050 |

Interpretación, limitada a lo observable:

- Varios de los pesos más negativos son nombres propios o de dominio (`enron`, `vince`, `linguistics`). Eso indica que parte de los correos legítimos del dataset proceden de fuentes concretas y que el modelo aprendió rasgos de esas fuentes, no solo patrones generales de legitimidad. Es una limitación de generalización (sección 13).
- `http` tiene peso positivo y `urltoken`, negativo. La expresión `_URL` de `clean_text` solo sustituye `http://…`, `https://…` o `www.…` contiguos. Por tanto, el token `http` corresponde a textos donde esa cadena aparece sin ese formato. La causa exacta en el dataset **no se verificó**.

### 5.4 Proceso de predicción y cálculo de probabilidades

`PhishingPredictor.predict(subject, body)` (`backend/app/ml/predictor.py`):

1. `text = build_model_input(subject, body)`.
2. `p = pipeline.predict_proba([text])[0][índice de la clase 1]`. Internamente ejecuta `clean_text`, la transformación TF-IDF y $\sigma(w^\top x + b)$.
3. Clasificación con el umbral 0,5 y nivel de riesgo con los umbrales 0,30 y 0,70.
4. Contribuciones $x_j w_j$ y los 6 términos principales de cada clase.
5. `detect_language(text)` e `is_supported` dan `reliable`. Si no es fiable, se añade un aviso al resumen.
6. Devuelve `Prediction(result, phishing_probability con 4 decimales, risk_level, explanation, language, reliable)`.

El modelo se carga **una sola vez** al iniciar la API: `lifespan` → `load_model_state`. Si falta o su hash no coincide,
`/api/analyze` responde 503 (`dependencies.get_predictor`).

Las probabilidades **no están calibradas**: no existe `CalibratedClassifierCV` en el código.

El diagrama del flujo completo de entrenamiento es el **16.3** y el de clasificación de un correo nuevo, el **16.2**.

### 5.5 Machine Learning frente a reglas heurísticas

| Componente | Tipo | ¿Se entrena con datos? | Función | ¿Afecta a `result`? | Archivo |
|---|---|---|---|---|---|
| Pipeline TF-IDF + Regresión Logística | **Machine Learning** | **Sí** (14 016 correos) | Estima $P(\text{phishing})$ y clasifica | **Sí**: es lo único que lo determina | `ml/predictor.py` |
| Umbrales de decisión y riesgo | Regla fija | No | Convierte la probabilidad en etiqueta y nivel | Sí (aplica el umbral) | `ml/predictor.py` |
| Detector de idioma | Heurística (proporción de palabras vacías) | No | Marca `reliable = false` para idiomas distintos del inglés | No (solo marca la fiabilidad) | `ml/language.py` |
| Análisis de procedencia | Heurística (expresiones regulares, cabeceras, consultas externas) | No | Veredicto `probable_estafa`, `sospechoso`, `verificado` o `sin_senales` | **No**: se guarda aparte en `analyses.provenance` | `services/provenance_service.py` |
| Regla de etiquetado en Gmail | Regla | No | Etiquetar solo si `result = phishing` y `reliable` | No | `services/mailbox_service.py` |
| Regla de confirmación al enviar | Regla | No | Exigir `acknowledge_risk` si `result = phishing` y `reliable` | No | `services/compose_service.py` |

**Conclusión:** la clasificación `phishing`/`legítimo` que se guarda y se muestra la produce **exclusivamente el modelo
entrenado**. El análisis de procedencia es un **sistema de reglas** independiente: usa el resultado del modelo como una
entrada más de su veredicto (`model_phishing`), pero no modifica el resultado del modelo ni lo reentrena.

---

## 6. Métricas del modelo

### 6.1 Origen de los resultados

- **[Guardado]** `backend/trained_models/metrics.json`, generado por `scripts/evaluate_model.py` el 2026-10-28 15:32:17 UTC (copia en `evidence/metrics.json`).
- **[Auditoría]** Durante esta auditoría se cargó el modelo verificado y se reevaluó **en memoria** sobre los 3 505 correos de `test_split.csv`, sin escribir ningún archivo. Las métricas y la matriz de confusión **coinciden exactamente** con las guardadas.

### 6.2 Modelo seleccionado (Regresión Logística) en el conjunto de prueba

Umbral 0,5; clase positiva: phishing.

| Métrica | Fórmula | Valor |
|---|---|---:|
| Muestras de entrenamiento | — | 14 016 |
| Muestras de prueba | — | 3 505 |
| Accuracy | $(VP+VN)/N = (1268+2175)/3505$ | **0,9823** |
| Precision (phishing) | $VP/(VP+FP) = 1268/1289$ | **0,9837** |
| Recall (phishing) | $VP/(VP+FN) = 1268/1309$ | **0,9687** |
| F1-score (phishing) | $2PR/(P+R)$ | **0,9761** |
| ROC AUC | — | 0,9974 |
| Falsos positivos (FP) | Legítimos clasificados como phishing | **21** (tasa 0,96 %) |
| Falsos negativos (FN) | Phishing clasificados como legítimos | **41** (tasa 3,13 %) |

**Matriz de confusión** (filas: etiqueta real; columnas: predicción). También está como imagen en
`backend/trained_models/confusion_matrix.png`.

| | Predicho legítimo | Predicho phishing | Total |
|---|---:|---:|---:|
| **Real legítimo** | **2 175** (VN) | **21** (FP) | 2 196 |
| **Real phishing** | **41** (FN) | **1 268** (VP) | 1 309 |

**Resultados por clase** (`classification_report` en `metrics.json`):

| Clase | Precision | Recall | F1-score | Soporte |
|---|---:|---:|---:|---:|
| Legítimo | 0,9815 | 0,9904 | 0,9859 | 2 196 |
| Phishing | 0,9837 | 0,9687 | 0,9761 | 1 309 |
| Macro promedio | 0,9826 | 0,9796 | 0,9810 | 3 505 |
| Promedio ponderado | 0,9823 | 0,9823 | 0,9823 | 3 505 |

### 6.3 Comparación de modelos [Guardado, `training_report.json`]

**Validación cruzada** (5 particiones, solo entrenamiento; media ± desviación estándar):

| Modelo | Accuracy | Precision | Recall | F1 | Tiempo CV | Tiempo de ajuste |
|---|---|---|---|---|---:|---:|
| Multinomial Naive Bayes | 0,9750 ± 0,0029 | 0,9853 ± 0,0020 | 0,9471 ± 0,0065 | 0,9658 ± 0,0041 | 94,9 s | 59,2 s |
| **Regresión Logística** | **0,9837 ± 0,0016** | 0,9810 ± 0,0038 | **0,9752 ± 0,0037** | **0,9781 ± 0,0022** | 87,7 s | 64,4 s |

**Conjunto de prueba** (solo informativo; no se usó para elegir):

| Modelo | Accuracy | Precision | Recall | F1 | ROC AUC | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Multinomial Naive Bayes | 0,9740 | 0,9849 | 0,9450 | 0,9645 | 0,9975 | 19 | 72 |
| **Regresión Logística** | **0,9823** | 0,9837 | **0,9687** | **0,9761** | 0,9974 | 21 | **41** |

La Regresión Logística comete 2 falsos positivos más que Naive Bayes (21 frente a 19), pero **31 falsos negativos
menos** (41 frente a 72).

### 6.4 Por qué importan estas métricas en la detección de phishing

- **Falso negativo (FN = 41):** un correo phishing pasa como legítimo. Es el error **más peligroso**, porque el usuario puede entregar credenciales o datos. El **recall** de phishing mide la proporción detectada: 96,87 %.
- **Falso positivo (FP = 21):** un correo legítimo se marca como phishing. Genera molestias, pérdida de confianza en la herramienta y, con Gmail, etiquetas indebidas. La **precision** mide cuántas alertas son correctas: 98,37 %.
- **F1** resume el equilibrio entre ambas. Por eso es el criterio de selección (`ml/training.py`).
- **Accuracy** sola puede engañar con clases desbalanceadas (62,66 % / 37,34 %): un clasificador que siempre dijera «legítimo» obtendría 62,66 %.
- La interfaz explica este impacto en la página Modelo de IA (`frontend/src/pages/ModelPage.jsx`, tarjeta «Errores del modelo»).

### 6.5 Validez de las métricas

Las métricas corresponden a **este dataset en inglés** y a su definición amplia de la clase positiva. Con dos correos
sintéticos en español:

- [Guardado, `evidence/limitaciones.json`] el correo legítimo se clasificó **erróneamente como phishing** (P = 0,5814);
- [Auditoría] se reprodujo el mismo resultado: 0,5814, riesgo medio, idioma `es`, `reliable = false`.

No deben extrapolarse estas métricas a correos reales de otros orígenes o idiomas.

---

## 7. Arquitectura de la base de datos

### 7.1 Motor

**SQLite 3**, archivo `backend/phishiguard.db`, accedido con SQLAlchemy 2 en modo ORM declarativo (`backend/app/database.py`):

- `create_engine(..., check_same_thread=False)`;
- `sessionmaker(autoflush=False, expire_on_commit=False)`;
- una sesión por petición mediante `get_db`.

Las fechas se guardan en **UTC sin zona horaria** (`models/analysis.py:utc_now`). Al iniciar, `init_db` crea las
tablas y aplica migraciones ligeras:

- `ALTER TABLE ADD COLUMN` para las columnas nuevas;
- `DROP TABLE IF EXISTS mailbox_accounts` (tabla de una versión anterior);
- relleno de la columna `language` en análisis antiguos.

### 7.2 Tablas, columnas y tipos

Esquema tomado del ORM (`backend/app/models/*.py`) y verificado con `PRAGMA table_info` sobre la base real
[BD real, solo lectura].

**`users`** (2 filas)

| Columna | Tipo | Restricciones / información almacenada |
|---|---|---|
| `id` | INTEGER | PK, autoincremental |
| `email` | VARCHAR(320) | NOT NULL, UNIQUE, índice; correo en minúsculas (para el administrador, su nombre de usuario) |
| `name` | VARCHAR(120) | NOT NULL |
| `password_hash` | VARCHAR(300) | NULL; hash `scrypt$sal$digest`; nulo en cuentas de Google y en el administrador |
| `google_sub` | VARCHAR(100) | NULL, UNIQUE, índice; identificador estable de Google |
| `is_admin` | BOOLEAN | NOT NULL |
| `created_at` | DATETIME | NOT NULL |

**`analyses`** (28 filas)

| Columna | Tipo | Restricciones / información almacenada |
|---|---|---|
| `id` | INTEGER | PK, autoincremental |
| `user_id` | INTEGER | NULL; propietario (referencia lógica a `users.id`) |
| `sender` | VARCHAR(320) | NULL |
| `subject` | VARCHAR(500) | NULL |
| `body` | TEXT | NULL si el usuario eligió no guardarlo |
| `body_stored` | BOOLEAN | NOT NULL |
| `body_length` | INTEGER | NOT NULL |
| `result` | VARCHAR(20) | NOT NULL, índice; `phishing` o `legitimo` |
| `phishing_probability` | FLOAT | NOT NULL |
| `risk_level` | VARCHAR(10) | NOT NULL, índice; `bajo`, `medio` o `alto` |
| `model_name` | VARCHAR(100) | NOT NULL |
| `explanation` | TEXT | NULL; JSON con resumen, términos, idioma y descargo |
| `source` | VARCHAR(20) | NOT NULL, `DEFAULT 'manual'`, índice; `manual` o `gmail` |
| `message_id` | VARCHAR(500) | NULL, índice; Message-ID de Gmail para no analizar dos veces |
| `language` | VARCHAR(15) | NULL; `en`, `es`, `otro` o `desconocido` |
| `provenance` | TEXT | NULL; JSON del análisis heurístico de procedencia |
| `created_at` | DATETIME | NOT NULL, índice |

**`gmail_accounts`** (1 fila)

| Columna | Tipo | Restricciones / información almacenada |
|---|---|---|
| `id` | INTEGER | PK |
| `user_id` | INTEGER | NULL; referencia lógica a `users.id`; como máximo una cuenta por usuario (`save_account` borra la anterior) |
| `email` | VARCHAR(320) | NOT NULL |
| `encrypted_refresh_token` | TEXT | NOT NULL; **cifrado con Fernet** |
| `needs_reauth` | BOOLEAN | NOT NULL |
| `scopes` | TEXT | NOT NULL, `DEFAULT ''`; permisos concedidos |
| `linked_at` | DATETIME | NOT NULL |

**`sent_messages`** (3 filas). El cuerpo del correo enviado **no** se guarda.

| Columna | Tipo | Restricciones / información almacenada |
|---|---|---|
| `id` | INTEGER | PK |
| `user_id` | INTEGER | NULL; referencia lógica a `users.id` |
| `to_addresses` | VARCHAR(2000) | NOT NULL |
| `subject` | VARCHAR(500) | NULL |
| `phishing_probability` | FLOAT | NOT NULL |
| `risk_level` | VARCHAR(10) | NOT NULL |
| `risk_acknowledged` | BOOLEAN | NOT NULL; enviado pese al aviso de phishing |
| `gmail_message_id` | VARCHAR(100) | NOT NULL |
| `created_at` | DATETIME | NOT NULL, índice |

**`app_settings`** (2 filas: las claves `google_client_id` y `google_client_secret`)

| Columna | Tipo | Restricciones / información almacenada |
|---|---|---|
| `key` | VARCHAR(100) | PK |
| `value` | TEXT | NOT NULL; el secreto del cliente se guarda **cifrado con Fernet** |
| `updated_at` | DATETIME | NOT NULL |

### 7.3 Claves y relaciones

- **Claves primarias:** `id` en las tablas `users`, `analyses`, `gmail_accounts` y `sent_messages`; `key` en `app_settings`.
- **Claves foráneas:** **no existen**. Ningún modelo declara `ForeignKey` y `PRAGMA foreign_key_list` devuelve vacío en las cinco tablas [BD real, solo lectura]. Tampoco se definen `relationship()` de SQLAlchemy.
- **Relaciones lógicas,** aplicadas en la capa de servicios filtrando siempre por `user_id` (`analysis_service.py`, `stats_service.py`, `mailbox_account_service.py`, `compose_service.py`):
  - `users` 1 — 0..N `analyses`;
  - `users` 1 — 0..1 `gmail_accounts`;
  - `users` 1 — 0..N `sent_messages`;
  - `app_settings` no tiene relaciones (configuración global).
- **Hallazgo:** en la base real **no existen** los índices sobre `user_id` (`ix_analyses_user_id`, `ix_gmail_accounts_user_id`, `ix_sent_messages_user_id`).
  - Esas columnas se añadieron a una base existente con `ALTER TABLE`, y la migración no crea índices.
  - Una base creada desde cero sí los tendría, porque el ORM declara `index=True`.
  - Índices existentes: `ix_analyses_result`, `ix_analyses_created_at`, `ix_analyses_source`, `ix_analyses_message_id`, `ix_analyses_risk_level`, `ix_sent_messages_created_at`, `ix_users_google_sub` e `ix_users_email`.

El diagrama entidad-relación es el **16.4**.

### 7.4 Operaciones CRUD

| Tabla | Crear | Leer | Actualizar | Eliminar |
|---|---|---|---|---|
| `users` | `register_user`, `login_with_google`, `ensure_admin` | `authenticate`, `get_user`, búsqueda por `google_sub` o `email` | `google_sub` al enlazar con Google; correo del administrador | — (no implementado) |
| `analyses` | `save_analysis` (manual y Gmail) | `list_analyses` (paginado y filtrado), `get_analysis`, `compute_stats`, deduplicación por `message_id` | `provenance` (relleno en la sincronización), `language` (relleno en `init_db`), `user_id` (`ensure_admin`) | `delete_analysis` |
| `gmail_accounts` | `save_account` | `get_account`, `linked_user_ids` | `needs_reauth` (`mark_needs_reauth`) | `delete_account`; también `save_account` borra la anterior |
| `sent_messages` | `send_message` | `list_sent` | — | — |
| `app_settings` | `save_google_credentials` | `stored_google_credentials`, `effective_settings` | Reemplazo (borrar e insertar) | `delete_google_credentials` |

### 7.5 Registro de un análisis y recuperación desde el historial

**Registro** (`backend/app/services/analysis_service.py:save_analysis`):

1. Ejecuta `predictor.predict(subject, body)`.
2. Ejecuta `build_provenance(...)` con el mensaje MIME, si existe.
3. Construye `Analysis(...)`. Si `store_body` es falso, guarda `body = None` y solo `body_length`. `explanation` y `provenance` se serializan con `json.dumps`.
4. Hace `db.add`, `db.commit` y `db.refresh`, y registra en el log solo el id, el origen, el resultado y la probabilidad.

**Recuperación:**

- `GET /api/analyses` llama a `list_analyses`, que filtra por `user_id`, aplica `ILIKE` en remitente, asunto y cuerpo y los filtros `result`, `risk_level` y `source`, ordena por `created_at DESC, id DESC` y pagina con `OFFSET`/`LIMIT`. Devuelve `PaginatedAnalyses`.
- `GET /api/analyses/{id}` llama a `get_analysis`, que responde 404 si el análisis pertenece a otro usuario, y a `to_detail_dict`, que deserializa `explanation` y `provenance`.
- En el frontend, `HistoryPage.jsx` usa `AnalysesTable.jsx` y `AnalysisDetailModal.jsx`.

---

## 8. Desarrollo de los módulos

Se verificó cada módulo en el código, no solo su presencia en el menú (`NAV_ITEMS` en `frontend/src/layouts/AppLayout.jsx`).

### 8.1 Dashboard («Centro de seguridad»)

- **Indicadores:**
  - Correos analizados (`total`), Amenazas detectadas (`phishing`), Correos legítimos (`legitimo`).
  - Precisión del modelo: muestra la **accuracy** guardada (0,9823 → «98,2 %»), no la *precision*. Es una etiqueta de la interfaz.
- **Gráficas:**
  - «Actividad de análisis», con un selector de 7, 14 o 30 días (`TrendChart`, área con `by_day.total`).
  - «Clasificación de correos», una dona de legítimos y phishing con cantidades y porcentajes (`ClassificationDonut`).
- **Otros elementos:**
  - lista «Análisis recientes» (últimos 5) con acceso al detalle;
  - aviso «Vincule su Gmail» si Google está configurado y no hay cuenta vinculada.
- **Fuentes de datos:** agregaciones SQL de `analyses` del usuario (`stats_service.compute_stats`) y `metrics.json`.
- **Endpoints:** `GET /api/stats?days&tz_offset`, `GET /api/model/metrics`, `GET /api/mailbox/status` y `GET /api/analyses/{id}`.
- **Archivos frontend:** `pages/DashboardPage.jsx`, `components/charts.jsx`, `components/ui.jsx`, `components/AnalysisDetailModal.jsx`, `components/ConnectGmailButton.jsx`.
- **Archivos backend:** `routers/stats.py`, `services/stats_service.py`, `routers/model.py`, `routers/mailbox.py`.
- **Comprobado:** `tests/test_history_and_stats.py` (estadísticas); E2E «Dashboard con datos» [histórico]; revisión visual en el navegador el 04/11/2026 con una base de datos temporal.
- **Estado:** **Funcional**. Se actualiza cada 30 s y al recuperar el foco (`hooks/useAutoRefresh.js`).

### 8.2 Analizar correo

- **Formulario** (`pages/AnalyzePage.jsx`), con dos modos:
  - «Campos»: remitente, asunto y contenido.
  - «Correo completo»: pegar el mensaje con sus cabeceras.
  - Incluye la casilla «Guardar el contenido completo en el historial» y botones con dos correos de ejemplo sintéticos (`data/demoEmails.js`).
- **Validaciones en el cliente** (`validate` en `AnalyzePage.jsx`):
  - el cuerpo debe tener entre 10 y 50 000 caracteres;
  - el remitente, si se indica, debe tener formato de correo (como máximo 320 caracteres);
  - el asunto admite como máximo 500 caracteres;
  - el correo completo debe tener entre 10 y 200 000 caracteres.
- **Validaciones en el servidor:** `schemas/analysis.py:AnalyzeRequest` repite esos límites. Los errores 422 no reflejan la entrada (`main.py`).
- **Comunicación:** `api.analyze(payload)` hace `POST /api/analyze` con Bearer.
- **Procesamiento:**
  - Si llega `raw_email`, `email_parser.parse_raw_email_with_message` extrae `From`, `Subject` y el cuerpo. Prefiere `text/plain`; el HTML se convierte a texto quitando `script` y `style`, y los adjuntos se ignoran.
  - Después se aplican `build_model_input` y `clean_text` dentro del Pipeline.
- **Predicción:** `PhishingPredictor.predict` (sección 5.4).
- **Resultados mostrados:**
  - etiqueta PHISHING o LEGÍTIMO, nivel de riesgo y barra de probabilidad con el umbral (`ProbabilityMeter.jsx`);
  - fecha, modelo, número de registro y si se guardó el contenido;
  - panel de procedencia (`ProvenancePanel.jsx`);
  - explicación por términos con el aviso de idioma (`ExplanationPanel.jsx`);
  - advertencia de que el resultado es orientativo.
- **Almacenamiento:** `INSERT INTO analyses` con `source = 'manual'`.
- **Seguridad:** el contenido se muestra como texto. No existe `dangerouslySetInnerHTML` en `frontend/src` [Auditoría, búsqueda].
- **Archivos backend:** `routers/analyze.py`, `services/analysis_service.py`, `services/email_parser.py`, `services/provenance_service.py`, `ml/predictor.py`.
- **Comprobado:** `tests/test_analyze.py` (13 pruebas) y `tests/test_language.py`. Pasos E2E 9 a 12 [histórico]: sospechoso P = 0,9444 alto; legítimo P = 0,01 bajo; correo completo con `body_stored = false`.
- **Estado:** **Funcional**.

### 8.3 Redactar correo

- **Funcionamiento** (`pages/ComposePage.jsx`):
  - Campos Para, CC, Asunto y Mensaje.
  - El botón «Revisar con IA» llama a `POST /api/compose/check`, que **solo clasifica** el texto con el mismo modelo y no guarda nada.
  - «Enviar» solo se habilita si la revisión corresponde al texto actual (`checkIsCurrent`).
  - Si el resultado es phishing fiable, aparece una casilla de confirmación que habilita «Enviar de todos modos».
  - Al enviar, se muestra la ventana `SentSuccessModal.jsx` y la lista de últimos envíos (`GET /api/compose/sent`).
- **Tecnología:**
  - `services/compose_service.py` construye el MIME con `email.message.EmailMessage` (From, To, Cc, Subject, Date, Message-ID).
  - Refresca el `access_token` y llama a `POST gmail/v1/users/me/messages/send`.
- **Generación o asistencia de redacción:** **no existe**. El módulo no genera, corrige ni sugiere texto: la IA solo **clasifica** el borrador. Se verificó en `compose_service.py` y `ComposePage.jsx`, donde no hay llamadas a modelos generativos.
- **Validaciones** (`schemas/compose.py`):
  - al menos un destinatario y como máximo 20 por campo, con formato válido y sin duplicados (sin distinguir mayúsculas);
  - se eliminan de CC las direcciones que ya están en Para;
  - el asunto admite como máximo 300 caracteres y **no puede contener saltos de línea**, lo que evita la inyección de cabeceras;
  - el cuerpo debe tener entre 1 y 50 000 caracteres y no puede estar en blanco;
  - el servidor **vuelve a predecir** y responde 409 si falta `acknowledge_risk`;
  - sin Gmail vinculado o sin el permiso `gmail.send`, responde 400.
- **Limitaciones:**
  - solo envía texto plano, sin adjuntos ni HTML;
  - el resultado en idiomas distintos del inglés no es fiable, así que no se exige confirmación (`tests/test_language.py::test_compose_in_spanish_does_not_force_confirmation`);
  - el cuerpo enviado no se guarda.
- **Archivos backend:** `routers/compose.py`, `services/compose_service.py`, `schemas/compose.py`.
- **Endpoints:** `POST /api/compose/check`, `POST /api/compose/send`, `GET /api/compose/sent` y `GET /api/mailbox/status`.
- **Comprobado:** `tests/test_setup_compose.py` (envío simulado, 409, validaciones). E2E «Redactar correo sin Gmail vinculado» [histórico]. La base real tiene 3 envíos, 2 de ellos con `risk_acknowledged = 1` [BD real, solo lectura].
- **Estado:** **Funcional** como «revisión con IA + envío». La asistencia de redacción **no está implementada**.

### 8.4 Historial

- **Almacenamiento:** tabla `analyses` (sección 7.5).
- **Recuperación:** listado paginado (10, 20 o 50 registros por página, según Configuración).
- **Búsqueda:** texto en remitente, asunto o cuerpo, con espera de 300 ms entre pulsaciones (`useDebounce`) y `ILIKE` en el servidor. Si el cuerpo no se guardó, no se puede buscar en él (`tests/test_analyze.py::test_privacy_option_does_not_store_body`).
- **Filtrado:** por resultado (phishing o legítimo), riesgo (bajo, medio o alto) y origen (manual o Gmail).
- **Eliminación:** ventana de confirmación (`ConfirmDeleteModal.jsx`) y `DELETE /api/analyses/{id}`, que devuelve 204.
- **Visualización:** tabla con fecha, remitente/asunto, insignias «Gmail» y «Poco fiable», resultado, P(phishing) y riesgo. El modal de detalle muestra el cuerpo (si se guardó), la explicación y la procedencia. Se puede abrir con `?id=` en la URL.
- **Archivos frontend:** `pages/HistoryPage.jsx`, `components/AnalysesTable.jsx`, `AnalysisDetailModal.jsx`, `ConfirmDeleteModal.jsx`, `hooks/useDebounce.js`.
- **Archivos backend:** `routers/analyses.py`, `services/analysis_service.py`.
- **Endpoints:** `GET /api/analyses`, `GET /api/analyses/{id}` y `DELETE /api/analyses/{id}`.
- **Comprobado:** `tests/test_history_and_stats.py` y `tests/test_users.py` (aislamiento entre usuarios). E2E «Historial: listado, búsqueda, filtro y detalle» y «Eliminar un registro» [histórico].
- **Estado:** **Funcional**. No existe exportación ni borrado en bloque.

### 8.5 Estadísticas

- **Métricas presentadas:**
  - total de análisis y cantidad dentro del rango elegido;
  - porcentaje de phishing;
  - número de análisis de riesgo alto (P ≥ 70 %);
  - probabilidad media de phishing.
- **Consultas** (`stats_service.compute_stats`):
  - `COUNT(id)`;
  - `GROUP BY result`;
  - `GROUP BY risk_level`;
  - `AVG(phishing_probability)`;
  - registros desde el primer día del rango, agrupados por fecha local con el `tz_offset` del navegador;
  - los últimos 5.
- **Gráficas** (`components/charts.jsx`):
  - «Evolución de análisis por día» (`ActivityChart`, áreas apiladas de phishing y legítimos);
  - «Phishing vs. legítimos» (`DistributionChart`, dona);
  - «Niveles de riesgo» (`RiskChart`, barras);
  - tabla de resultados recientes.
- **Rango:** 7, 30 o 90 días (`SegmentedControl`). El valor inicial se toma de Configuración.
- **Actualización:** `useAutoRefresh` cada 30 s y al recuperar el foco.
- **Archivos:** `pages/StatisticsPage.jsx`; en el backend, `routers/stats.py` y `services/stats_service.py`.
- **Endpoint:** `GET /api/stats`.
- **Comprobado:** `test_stats_empty_state`, `test_stats_are_computed_from_database`, `test_stats_parameter_validation`. E2E «Estadísticas» [histórico].
- **Estado:** **Funcional**.

### 8.6 Configuración

- **Preferencias** (`pages/SettingsPage.jsx`):
  - tarjeta «Gmail vinculado» (`MailboxCard.jsx`): estado, cuenta enmascarada, etiqueta, alcance y frecuencia, botones «Analizar bandeja ahora», «Ver historial» y «Desvincular», y resumen de la última sincronización;
  - registros por página;
  - rango por defecto de Estadísticas.
- **Apariencia:** tema claro, oscuro o según el sistema (`hooks/useTheme.jsx`). El oscuro es el predeterminado (clave `phishiguard-theme-v2`).
- **Privacidad:** interruptor «Guardar el contenido completo de los correos», que fija el valor inicial de la casilla en Analizar correo.
- **Administración:**
  - aviso si se usan las credenciales predeterminadas `admin`/`admin` (`GET /api/auth/me` → `default_credentials`);
  - para el administrador, enlaces «Cambiar credenciales de Google» y «Ver la guía de configuración» (abren `SetupWizard`) y la tarjeta «Modelo de IA» con el enlace a `/modelo`.
- **Persistencia:**
  - Las preferencias de interfaz se guardan en **`localStorage` del navegador** (`phishiguard-settings` en `hooks/useSettings.jsx` y `phishiguard-theme-v2`). **No se sincronizan con el servidor.**
  - La preferencia de privacidad del frontend **no afecta a Gmail**: los correos importados se rigen por `STORE_EMAIL_BODY` en el servidor (verdadero por defecto, `config.py`).
- **Archivos backend:** `routers/auth.py` (`/me`), `routers/mailbox.py`, `routers/setup.py`.
- **Endpoints:** `GET /api/auth/me`, `GET /api/mailbox/status`, `POST /api/mailbox/sync`, `DELETE /api/mailbox/account`, `POST /api/mailbox/google/start`, `GET /api/setup/status` y `POST /api/setup/google`.
- **Comprobado:** E2E «Configuración y prueba de conexión» [histórico]; `tests/test_setup_compose.py`.
- **Estado:** **Funcional**. **Parcial** en un punto: no hay botón para borrar las credenciales de Google, aunque existen `DELETE /api/setup/google` y `api.deleteGoogleCredentials`.

### 8.7 Integración Gmail

- **Autenticación OAuth:** flujo de código de autorización con PKCE S256 y `state` de un solo uso (sección 9).
- **Obtención de correos:** `messages.list` con `in:inbox newer_than:7d` y `maxResults = 25`, seguido de `messages.get` en formato `raw`.
- **Análisis automático:** `save_analysis(source = "gmail")` por cada mensaje nuevo con cuerpo de al menos 10 caracteres.
- **Etiquetado:** `PhishiGuard/Sospechoso` solo si el resultado es phishing **y** el idioma es fiable.
- **Sincronización:** tarea `asyncio` cada 5 minutos mientras el backend está encendido, y también manual.
- **Manejo de errores:** sección 9.4.
- **Archivos frontend:** `components/MailboxCard.jsx`, `GmailLinkModal.jsx`, `ConnectGmailButton.jsx`, `layouts/AppLayout.jsx` (indicador de Gmail), `components/SetupWizard.jsx`.
- **Archivos backend:** `routers/mailbox.py`, `services/google_client.py`, `services/mailbox_service.py`, `services/mailbox_account_service.py`, `services/email_parser.py`, `main.py` (tarea periódica).
- **Endpoints:** `GET /api/mailbox/status`, `POST /api/mailbox/google/start`, `GET /api/mailbox/google/callback`, `POST /api/mailbox/sync` y `DELETE /api/mailbox/account`.
- **Comprobado:**
  - `tests/test_mailbox.py` (15 pruebas), `test_language.py::test_sync_does_not_label_unreliable_results` y `test_provenance.py::test_gmail_sync_stores_provenance`, todas con una **Gmail API simulada** (`FakeGoogle`);
  - uso real: 1 cuenta vinculada y 28 análisis con origen Gmail [BD real, solo lectura].
- **No verificado en esta auditoría:** que la etiqueta exista en la cuenta real de Gmail. Requiere abrir Gmail con la cuenta del usuario y no se hizo.
- **Estado:** **Funcional**, con las limitaciones de la sección 13.

### 8.8 Módulos adicionales

| Módulo | Archivos | Endpoints | Estado |
|---|---|---|---|
| Inicio de sesión y registro | `pages/LoginPage.jsx`, `pages/GoogleAuthCallbackPage.jsx`, `hooks/useAuth.jsx`; `routers/auth.py`, `services/user_service.py`, `services/auth_service.py` | `/api/auth/*`, `/api/mailbox/google/callback` | Funcional (`tests/test_auth.py`, `tests/test_users.py`) |
| Modelo de IA (informativo) | `pages/ModelPage.jsx`, `components/ConfusionMatrix.jsx`; `routers/model.py` | `/api/model/info`, `/api/model/metrics`, `/api/model/confusion-matrix.png` | Funcional. La ruta `/modelo` no está restringida a administradores (solo se oculta el enlace) |
| Configuración inicial de Google | `components/SetupWizard.jsx` (8 pasos); `routers/setup.py`, `services/setup_service.py` | `/api/setup/status`, `/api/setup/google` | Funcional (`tests/test_setup_compose.py`) |
| Procedencia (heurística) | `components/ProvenancePanel.jsx`; `services/provenance_service.py` | Incluido en `/api/analyze` y `/api/analyses/{id}` | Funcional (`tests/test_provenance.py`) |

---

## 9. Funcionamiento de la Gmail API

### 9.1 Flujo paso a paso y verificación

| # | Paso | ¿Implementado? | Implementación | Evidencia |
|---|---|---|---|---|
| 1 | El usuario elige vincular Gmail | Sí | `ConnectGmailButton.jsx` (en el modal posterior al inicio de sesión, el Dashboard, Configuración y Redactar) | Código; E2E [histórico] |
| 2 | Inicio de la autorización | Sí | `POST /api/mailbox/google/start`: `OAuthStateStore.create("gmail", user_id)` y `authorization_url` con `scope = gmail.modify gmail.send`, `access_type=offline`, `prompt=consent`, `code_challenge_method=S256` | `test_start_returns_google_consent_url` |
| 3 | Autenticación con Google | Sí, en Google | El usuario inicia sesión y concede los permisos **en la página de Google**; PhishiGuard nunca ve la contraseña | E2E: redirección a `accounts.google.com` [histórico] |
| 4 | Obtención y almacenamiento de tokens | Sí | Callback: `consume(state)`, `exchange_code(code, verifier)`, comprobación del scope y del `refresh_token`, `GET /profile`, `save_account` (**refresh token cifrado con Fernet**). El `access_token` no se guarda | `test_callback_links_account_and_stores_token_encrypted` |
| 5 | Solicitud de mensajes | Sí | `refresh_access_token` y luego `GET /messages?q=in:inbox newer_than:7d&maxResults=25`. **Solo la primera página** | `test_sync_reads_without_modifying_and_labels_only_phishing` |
| 6 | Extracción del contenido | Sí | `GET /messages/{id}?format=raw`, decodificación base64url y `parse_raw_bytes`: From, Subject y cuerpo (`text/plain` o HTML convertido a texto, sin adjuntos) | `services/email_parser.py` |
| 7 | Preprocesamiento | Sí | `build_model_input` + `clean_text` dentro del Pipeline | `ml/preprocessing.py` |
| 8 | Ejecución del modelo | Sí | `save_analysis` llama a `predictor.predict` | `mailbox_service.py` |
| 9 | Clasificación | Sí | Umbral 0,5, riesgo e idioma; los no fiables se cuentan como `unreliable` | `test_sync_does_not_label_unreliable_results` |
| 10 | Etiquetado de sospechosos | Sí | `get_or_create_label("PhishiGuard/Sospechoso")` y `POST /messages/{id}/modify {addLabelIds}`; **solo añade** etiquetas, nunca borra, mueve, archiva ni marca como leído | `test_sync_reads_without_modifying_and_labels_only_phishing` |
| 11 | Registro de resultados | Sí | `INSERT INTO analyses (source='gmail', message_id, provenance)`; resumen en memoria (`mailbox_last_sync`) y en `GET /api/mailbox/status` | `test_second_sync_skips_already_analyzed`; 28 filas con `source='gmail'` [BD real, solo lectura] |

Además, la sincronización:

- omite los mensajes ya analizados (`Message-ID` + `user_id`);
- completa la procedencia de análisis antiguos sin reclasificarlos (`test_sync_backfills_provenance_of_old_analyses`);
- impide dos sincronizaciones simultáneas (`threading.Lock`).

### 9.2 Permisos OAuth

| Flujo | Permisos (scopes) | Uso | Archivo |
|---|---|---|---|
| Vincular Gmail | `https://www.googleapis.com/auth/gmail.modify` | Leer mensajes y añadir etiquetas. Según `docs/vincular_gmail.md`, es el permiso mínimo de Google que permite etiquetar | `google_client.py:GMAIL_SCOPE` |
| Vincular Gmail | `https://www.googleapis.com/auth/gmail.send` | Enviar los correos redactados (opcional: sin él, `can_send = false`) | `google_client.py:GMAIL_SEND_SCOPE` |
| Iniciar sesión con Google | `openid`, `email`, `profile` | Nombre y correo verificado | `google_client.py:LOGIN_SCOPES` |

### 9.3 Medidas de seguridad

- **PKCE S256 y `state`:** `code_verifier` de 64 bytes; `state` de 32 bytes, de un solo uso, que caduca a los 600 s (`OAuthStateStore`). Se rechazan los `state` inventados o reutilizados (`test_callback_rejects_invalid_or_reused_state`).
- **Cifrado:** el refresh token y el secreto del cliente se cifran con **Fernet** usando `SECRET_KEY` o `backend/.secret_key`. Nunca se devuelven al navegador: el estado solo expone la cuenta enmascarada, por ejemplo `es********@gmail.com` (`mask_address`, `test_mask_address`).
- **Revocación:** `DELETE /api/mailbox/account` borra el registro y revoca el token en Google (`test_unlink_revokes_token`).
- **Sesión tras «Continuar con Google»:** el token de PhishiGuard viaja en el **fragmento** de la URL (`#token=…`), que no se envía a ningún servidor.
- **Logs** sin contenido ni destinatarios; la cuenta aparece enmascarada (`mailbox_service.py`, `compose_service.py`).
- **Verificación del correo:** se rechazan las cuentas de Google con `email_verified = false` (`GoogleOAuth.user_info`).
- **Permisos mínimos de escritura:** las pruebas verifican que no se llama a `/trash`, `/delete`, `batchDelete` ni `batchModify`, y que `modify` solo envía `addLabelIds`.

### 9.4 Manejo de errores

| Situación | Respuesta del sistema |
|---|---|
| `state` inválido o caducado | Redirección a `/configuracion?gmail=error&motivo=…` |
| El usuario cancela en Google, o no concede el permiso de Gmail | Motivo específico en la redirección (`test_callback_handles_cancel_and_missing_permission`) |
| Google no entrega `refresh_token` | Mensaje que indica quitar el acceso en myaccount.google.com/permissions y volver a intentarlo |
| `invalid_grant` o 401 (permiso caducado o revocado) | `needs_reauth = true` y aviso «volver a conectar» (`test_expired_permission_asks_to_reconnect`) |
| 403 por Gmail API deshabilitada | Mensaje con el enlace `…/gmail.googleapis.com?project=<id>` (`test_gmail_api_disabled_shows_how_to_enable_it`) |
| 403 por permiso insuficiente | Mensaje para volver a vincular marcando las casillas |
| Sin conexión con Google | `GoogleApiError("No se pudo conectar con Google (…)")`, tiempo límite de 30 s |
| Token no descifrable (cambió `SECRET_KEY`) | `StoredTokenError` → «vuelva a vincular» |
| Error al etiquetar un mensaje | Se añade a `errors[]` sin detener la sincronización |
| Error en la sincronización periódica | Se registra en el log y en `mailbox_last_error[user_id]`; el bucle continúa |

### 9.5 Restricciones observadas

- La app de Google **no está verificada**. En modo prueba admite hasta 100 usuarios de prueba y el permiso caduca a los 7 días. Publicada sin verificar, Google muestra la advertencia «Google no verificó esta app» y admite 100 personas en total (`docs/vincular_gmail.md`).
- La sincronización solo funciona **con el backend encendido**. La primera ocurre a los 5 minutos de arrancar, porque `periodic_mailbox_sync` espera antes de cada ciclo.
- Solo se revisan la bandeja de entrada, los últimos 7 días y como máximo 25 mensajes por ciclo, sin paginación ni sincronización incremental.

El diagrama de secuencia es el **16.6**.

---

## 10. API REST

Base `http://localhost:8000`. FastAPI genera `/docs` (Swagger UI) y `/openapi.json`. Hay **25 endpoints
implementados**, todos en `backend/app/routers/`. «Usuario» significa que se exige un token Bearer válido y «Admin»,
además, que `is_admin` sea verdadero.

| Método | Endpoint | Función | Parámetros | Respuesta esperada | Archivo | Módulo que lo usa |
|---|---|---|---|---|---|---|
| GET | `/api/health` | Estado del servicio, la base de datos y el modelo | — | 200 `{status, version, database, model_loaded, model_name, model_error, store_email_body_default}` | `health.py` | Analizar correo (`useApiStatus`, cada 30 s) |
| GET | `/api/auth/providers` | Formas de inicio de sesión disponibles | — | `{google, registration}` | `auth.py` | Login |
| POST | `/api/auth/login` | Inicio de sesión | `{username, password}` | 200 `{access_token, token_type, expires_at, user}`; 401; 429 | `auth.py` | Login (`useAuth`) |
| POST | `/api/auth/register` | Crear cuenta | `{name, email, password ≥ 8}` | 201 sesión; 409 duplicado; 422; 429 | `auth.py` | Login |
| POST | `/api/auth/google/start` | URL de «Continuar con Google» | — | `{authorization_url}`; 400 si Google no está configurado | `auth.py` | Login |
| GET | `/api/auth/me` | Usuario actual | — (Usuario) | `{id, name, email, is_admin, has_password, google_linked, default_credentials}` | `auth.py` | Retorno de Google, Configuración |
| GET | `/api/mailbox/google/callback` | Retorno de Google (inicio de sesión o vinculación); oculto en Swagger | `code`, `state`, `error` | 307 a `/auth/google#token=…` o a `/configuracion?gmail=vinculado\|vinculado_sin_envio\|error` | `mailbox.py` | Navegador (redirección) |
| POST | `/api/analyze` | Analizar y guardar un correo | `{sender?, subject?, body?, raw_email?, store_body?}` (Usuario) | 201 `AnalyzeResponse` (resultado, probabilidad, riesgo, explicación, procedencia, idioma, `reliable`, `label`); 422; 503 | `analyze.py` | Analizar correo |
| GET | `/api/analyses` | Historial paginado | `page`, `page_size 1-100`, `search ≤ 200`, `result`, `risk_level`, `source` (Usuario) | `{items, total, page, page_size, pages}` | `analyses.py` | Historial |
| GET | `/api/analyses/{analysis_id}` | Detalle | `analysis_id` (Usuario) | `AnalysisDetail`; 404 | `analyses.py` | Historial, Dashboard, Estadísticas (modal de detalle) |
| DELETE | `/api/analyses/{analysis_id}` | Eliminar | `analysis_id` (Usuario) | 204; 404 | `analyses.py` | Historial |
| GET | `/api/stats` | Estadísticas | `days 1-365` (30), `tz_offset -840…840` (Usuario) | `{total, phishing, legitimo, phishing_percentage, high_risk, risk_distribution, average_phishing_probability, by_day[], days, recent[]}` | `stats.py` | Dashboard, Estadísticas |
| GET | `/api/model/info` | Metadatos del modelo | — (Usuario) | `{loaded, error, metadata, decision_threshold, risk_thresholds}` | `model.py` | Modelo de IA |
| GET | `/api/model/metrics` | Métricas de evaluación | — (Usuario) | `{evaluation, training, dataset}`; 404 | `model.py` | Modelo de IA, Dashboard |
| GET | `/api/model/confusion-matrix.png` | Imagen de la matriz | — (Usuario) | `image/png`; 404 | `model.py` | Modelo de IA (botón «PNG») |
| GET | `/api/mailbox/status` | Estado del Gmail vinculado | — (Usuario) | `{google_configured, linked, needs_reauth, can_send, user (enmascarado), label, apply_label, lookback_days, max_messages, auto_sync_minutes, store_body, last_sync, last_error}` | `mailbox.py` | Barra superior, Dashboard, Configuración, Redactar, modal de Gmail |
| POST | `/api/mailbox/google/start` | URL de «Vincular Gmail» | — (Usuario) | `{authorization_url}`; 400 | `mailbox.py` | Botón «Vincular Gmail», asistente |
| DELETE | `/api/mailbox/account` | Desvincular y revocar | — (Usuario) | 204; 404 | `mailbox.py` | Configuración |
| POST | `/api/mailbox/sync` | Analizar ahora la bandeja | — (Usuario) | `{fetched, analyzed, skipped, phishing, labeled, unreliable, errors, started_at, finished_at}`; 400; 502; 503 | `mailbox.py` | Configuración, modal de Gmail |
| POST | `/api/compose/check` | Revisar un borrador con la IA | `{subject ≤ 300, body 1-50 000}` (Usuario) | `{result, label, phishing_probability, risk_level, explanation, language, reliable, requires_confirmation}` | `compose.py` | Redactar |
| POST | `/api/compose/send` | Enviar con Gmail | `{to[], cc[], subject, body, acknowledge_risk}` (Usuario) | 201 `SentMessageOut`; 409 `{detail, check}`; 400; 422; 502 | `compose.py` | Redactar |
| GET | `/api/compose/sent` | Últimos envíos | `limit 1-50` (10) (Usuario) | `SentMessageOut[]` | `compose.py` | Redactar |
| GET | `/api/setup/status` | Estado de la configuración inicial | — (Usuario) | `{google_configured, source, client_id (enmascarado), redirect_uri, javascript_origin, gmail_linked, can_configure}` | `setup.py` | Asistente de configuración, AppLayout |
| POST | `/api/setup/google` | Comprobar con Google y guardar las credenciales | `{client_id, client_secret}` (Admin) | 200 `SetupStatus`; 400 rechazadas; 403; 422 | `setup.py` | Asistente de configuración |
| DELETE | `/api/setup/google` | Borrar las credenciales guardadas | — (Admin) | 204; 403 | `setup.py` | **Ninguno** (sin botón en la interfaz) |

Errores comunes (`main.py`):

- **422:** `{detail, errors[{field, message}]}`, sin el valor recibido.
- **500:** `{"detail": "Error interno del servidor."}`.
- **401:** incluye `WWW-Authenticate: Bearer`.

---

## 11. Pruebas realizadas

### 11.1 Resumen de ejecuciones

| Ejecución | Tipo | Fecha | Resultado | Evidencia |
|---|---|---|---|---|
| **A1** | pytest completo del backend | **04/11/2026 23:09 (UTC-4), ejecutada en esta auditoría** | **142 aprobadas, 0 fallidas, 0 omitidas, 0 errores** (13,93 s) | Salida de consola y JUnit XML en una carpeta temporal |
| **A2** | Compilación de producción del frontend (`vite build`, salida en una carpeta temporal) | 04/11/2026, esta auditoría | Correcta | Salida de consola |
| **A3** | Verificaciones de solo lectura del modelo y del dataset (sección 11.9) | 04/11/2026, esta auditoría | Todas coinciden con lo guardado | Salida de consola |
| H1 | pytest (ejecución histórica) | 04/11/2026 21:17 | 141 aprobadas (había 141 pruebas en esa fecha) | `evidence/pytest_resultados.txt` |
| H2 | `npm run check:api -- --analyze` | 04/11/2026 16:39 | 9/9 comprobaciones correctas | `evidence/check_api_resultados.txt` |
| H3 | `npm run test:e2e` (Edge, Playwright) | 05/11/2026 00:04 UTC (04/11 20:04 UTC-4) | 23/23 pasos correctos | `evidence/e2e_results.json`, `evidence/screenshots/` |
| H4 | `scripts.demo_predictions` | 28/10/2026 | 2/2 coinciden con lo esperado | `evidence/demo_predictions.json` |
| H5 | `scripts.limitations_check` | 28/10/2026 | El correo legítimo en español se clasificó como phishing | `evidence/limitaciones.json` |

**No ejecutadas en esta auditoría:** H2 (`check:api`) y H3 (E2E). Ambas crean análisis en la base de datos del backend
en marcha, que es la base real del usuario (`README.md`: «`npm run test:e2e` crea análisis reales en la base de datos
configurada»). Además, `frontend/scripts/e2e-ui.mjs` se adaptó al rediseño visual del 04/11/2026 **después** de H3 y
**no se ha vuelto a ejecutar**.

**Condiciones de las pruebas pytest** (`backend/tests/conftest.py`):

- base SQLite **temporal** por prueba;
- modelo pequeño entrenado con **20 frases sintéticas** (solo verifica el funcionamiento; no se usa para métricas);
- consultas externas y sincronización periódica desactivadas;
- Google y Gmail sustituidos por el transporte simulado `FakeGoogle` (`tests/test_mailbox.py`).

En las tablas siguientes, el «Resultado obtenido» de las pruebas pytest corresponde a la ejecución **A1**: todas las
aserciones se cumplieron.

### 11.2 Pruebas unitarias

| ID | Prueba (`tests/…`) | Objetivo | Datos de entrada | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|---|
| PU-01 | `test_ml_pipeline.py::test_clean_text_normalizes_content` | Verificar la limpieza de texto | `<p>URGENT!</p> Visit https://… me@x.com &amp; pay 1,000 now` | `urgent visit urltoken or mail emailtoken pay numtoken now` | Igual al esperado | Aprobada (A1) |
| PU-02 | `test_ml_pipeline.py::test_clean_text_handles_empty_and_long_values` | Nulos y truncado | `None`; texto de 40 000 caracteres | `""`; longitud ≤ 20 000 | Igual al esperado | Aprobada (A1) |
| PU-03 | `test_ml_pipeline.py::test_build_model_input_joins_subject_and_body` | Entrada del modelo | («Asunto», «Cuerpo»); (None, «Cuerpo») | `Asunto\nCuerpo`; `Cuerpo` | Igual al esperado | Aprobada (A1) |
| PU-04 | `test_ml_pipeline.py::test_normalize_label` (7 casos) | Mapeo de etiquetas | `Phishing Email`, `Safe Email`, `phishing`, `ham`, `1`, `0.0`, `spam` | 1, 0, 1, 0, 1, 0, None | 7/7 correctos | Aprobada (A1) |
| PU-05 | `test_ml_pipeline.py::test_prepare_dataset_cleans_records` | Limpieza del dataset | 8 filas con nulos, vacíos, `empty` contradictorio, duplicado y etiqueta desconocida | Eliminados: vacíos 2, desconocida 1, contradictorios 2, duplicado 1; quedan 2 | Igual al esperado | Aprobada (A1) |
| PU-06 | `test_ml_pipeline.py::test_prepare_dataset_validates_columns_and_classes` | Validación de estructura | Columnas desconocidas; una sola clase | `DatasetError` | Excepción lanzada | Aprobada (A1) |
| PU-07 | `test_ml_pipeline.py::test_compute_metrics_counts_errors` | Cálculo de métricas | y = [0,0,1,1], ŷ = [0,1,0,1] | FP = 1, FN = 1, matriz [[1,1],[1,1]], accuracy 0,5 | Igual al esperado | Aprobada (A1) |
| PU-08 | `test_ml_pipeline.py::test_select_best_prefers_precision_on_ties` | Criterio de selección | F1 0,900 frente a 0,898 (empate) y 0,900 frente a 0,80 | Empate: el de mayor precisión; sin empate: el de mayor F1 | Igual al esperado | Aprobada (A1) |
| PU-09 | `test_model.py::test_risk_levels` (6 casos) | Umbrales de riesgo | p = 0; 0,29; 0,3; 0,69; 0,7; 1,0 | bajo, bajo, medio, medio, alto, alto | 6/6 correctos | Aprobada (A1) |
| PU-10 | `test_language.py::test_detect_language` (5 casos) | Detección de idioma | Inglés, español, «Transferencia QR», alemán, vacío | en, es, desconocido, otro, desconocido | 5/5 correctos | Aprobada (A1) |
| PU-11 | `test_language.py::test_is_supported` | Idiomas fiables | en, desconocido, es, otro | Verdadero, verdadero, falso, falso | Igual al esperado | Aprobada (A1) |
| PU-12 | `test_users.py::test_password_hashing` | Hash de contraseñas | `mi-clave-123` | Prefijo `scrypt$`, verificación correcta y sal distinta en cada hash | Igual al esperado | Aprobada (A1) |
| PU-13 | `test_mailbox.py::test_mask_address` | Enmascarar la cuenta | `ab@gmail.com`, `estudiante@gmail.com` | `ab*@…`, `es********@…` | Igual al esperado | Aprobada (A1) |
| PU-14 | `test_provenance.py::test_lookalike_brand` (7 casos) | Dominios imitadores | `paypa1-support.com`, `secure-g00gle.net`, `paypal.com`, `mail.google.com`, `bcp.com.bo`, `yape-premios.xyz`, `example.com` | paypal, google, None, None, None, yape, None | 7/7 correctos | Aprobada (A1) |
| PU-15 | `test_provenance.py::test_registrable_domain_and_private_ips` | Dominio raíz e IP privadas | `mail.bcp.com.bo`, `a.b.example.com`, `Received` con 10.0.0.1 | `bcp.com.bo`, `example.com`, sin origen | Igual al esperado | Aprobada (A1) |
| PU-16 | `test_provenance.py::test_genuine_bank_email_is_verified` | Correo auténtico | Cabeceras sintéticas con SPF, DKIM y DMARC = pass y consultas simuladas | Veredicto `verificado`, IP 200.105.140.10 y ubicación simulada «Bolivia/La Paz» | Igual al esperado | Aprobada (A1) |
| PU-17 | `test_provenance.py::test_spoofed_paypal_is_probable_scam` | Suplantación | `paypa1-support.com`, SPF y DMARC fallidos, Reply-To en gmail, dominio reciente, frases de urgencia | `probable_estafa` con señales altas | Igual al esperado | Aprobada (A1) |
| PU-18 | `test_provenance.py::test_without_headers_uses_sender_and_body_only` | Sin cabeceras | Remitente `micr0soft-help.com` + «Ganaste un premio, envía tu PIN» | `probable_estafa`, `headers_available = false` | Igual al esperado | Aprobada (A1) |
| PU-19 | `test_provenance.py::test_lookups_disabled_do_not_call_network` | Privacidad (sin red) | `Lookups(enabled=False)` | Ninguna llamada externa | 0 llamadas | Aprobada (A1) |
| PU-20 | `test_auth.py::test_invalid_and_expired_tokens_are_rejected` | Firma y caducidad del token | Token `abc.def`, token caducado, token firmado con otra clave | 401 / `None` | Igual al esperado | Aprobada (A1) |

### 11.3 Pruebas del modelo de IA

| ID | Prueba | Objetivo | Datos de entrada | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|---|
| IA-01 | `test_model.py::test_real_trained_model_loads_and_predicts` | Cargar y usar el **modelo real** (`trained_models/`) | Correos sintéticos sospechoso y legítimo | P ∈ [0,1], resultado válido, términos reconocidos > 0 | Igual al esperado | Aprobada (A1) |
| IA-02 | `test_model.py::test_tampered_model_is_rejected` | Integridad SHA-256 | `.joblib` con bytes añadidos | `ModelIntegrityError`; `/health` → `model_loaded = false`; `/analyze` → 503 | Igual al esperado | Aprobada (A1) |
| IA-03 | `test_model.py::test_missing_model_returns_503_and_404` | Ausencia del modelo | Directorio vacío | `/analyze` 503 con el mensaje; `/model/metrics` 404 | Igual al esperado | Aprobada (A1) |
| IA-04 | `test_model.py::test_model_info_reports_loaded_model` | Información del modelo | `GET /api/model/info` | `loaded = true`, SHA-256 presente, umbral 0,5 | Igual al esperado | Aprobada (A1) |
| IA-05 | `test_model.py::test_model_metrics_endpoint_returns_saved_json` | Exposición de métricas | `GET /api/model/metrics` | 200 con `accuracy` | Igual al esperado | Aprobada (A1) |
| IA-06 | `test_analyze.py::test_analyze_returns_real_prediction` | Predicción por la API | Correo sintético sospechoso | 201; P ∈ [0,1]; riesgo coherente con P; fecha UTC; descargo; términos > 0 | Igual al esperado | Aprobada (A1) |
| IA-07 | `test_analyze.py::test_model_separates_synthetic_examples` | Separación de clases | Sospechoso frente a legítimo | P(sospechoso) > P(legítimo) | Igual al esperado | Aprobada (A1) |
| IA-08 | `test_language.py::test_manual_analysis_marks_spanish_as_unreliable` | Aviso de idioma | Notificación sintética en español | `language = es`, `reliable = false`, «poco fiable» en el resumen | Igual al esperado | Aprobada (A1) |
| IA-09 | Reevaluación del modelo real | Reproducir las métricas guardadas | `test_split.csv` (3 505) | Coincidencia con `metrics.json` | Coincidencia exacta (11.9) | Aprobada (A3) |
| IA-10 | `scripts.demo_predictions` | Ejemplos de demostración | 2 correos sintéticos | phishing / legítimo | phishing 0,9444 / legítimo 0,0100 | Aprobada (H4, reproducida en A3) |
| IA-11 | `scripts.limitations_check` | Comportamiento en español | 2 correos sintéticos en español | Documentar el comportamiento | El legítimo se clasificó como phishing (0,5814) | Limitación registrada (H5, reproducida en A3) |

### 11.4 Pruebas de integración de la API

| ID | Prueba | Objetivo | Datos de entrada | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|---|
| PI-01 | `test_analyze.py::test_validation_errors` (6 casos) | Validación de `/analyze` | `{}`, cuerpo en blanco, cuerpo «corto», remitente inválido, 50 001 caracteres, asunto de 501 | 422 con el mensaje correspondiente | 6/6 correctos | Aprobada (A1) |
| PI-02 | `test_analyze.py::test_validation_does_not_echo_input` | No reflejar la entrada | Remitente `SECRETO-123` | 422 sin el valor | Igual al esperado | Aprobada (A1) |
| PI-03 | `test_analyze.py::test_raw_email_is_parsed` | Correo MIME multiparte | Cabeceras + texto + HTML con `<script>` | Remitente, asunto y cuerpo extraídos | Igual al esperado | Aprobada (A1) |
| PI-04 | `test_analyze.py::test_raw_html_email_is_converted_to_text` | HTML → texto | Correo `text/html` con `<script>` | Cuerpo sin `<` ni `alert` | Igual al esperado | Aprobada (A1) |
| PI-05 | `test_analyze.py::test_raw_email_without_body_is_rejected` | Correo sin cuerpo | Solo cabeceras | 422 | 422 | Aprobada (A1) |
| PI-06 | `test_auth.py::test_login_with_default_admin_credentials` | Login del administrador | `admin`/`admin` | 200, `is_admin`, `default_credentials = true` | Igual al esperado | Aprobada (A1) |
| PI-07 | `test_auth.py::test_login_with_wrong_credentials` | Login fallido | Contraseña errónea | 401 | 401 | Aprobada (A1) |
| PI-08 | `test_auth.py::test_protected_endpoints_require_token` (10 casos) | Rutas protegidas | 10 rutas sin token | 401 | 10/10 con 401 | Aprobada (A1) |
| PI-09 | `test_auth.py::test_health_is_public` | Salud pública | `GET /health` sin token | 200 | 200 | Aprobada (A1) |
| PI-10 | `test_auth.py::test_login_is_blocked_after_repeated_failures` | Bloqueo tras fallos | 5 intentos fallidos + 1 correcto | 429 | 429 | Aprobada (A1) |
| PI-11 | `test_auth.py::test_custom_credentials_from_settings` | Credenciales configurables | Administrador `docente` | `admin` 401; `docente` 200 | Igual al esperado | Aprobada (A1) |
| PI-12 | `test_auth.py::test_authenticated_flow_still_analyzes` | Flujo autenticado | Sesión + `/analyze` | 201 | 201 | Aprobada (A1) |
| PI-13 | `test_health_and_errors.py::test_backend_starts_and_reports_health` | Arranque | `GET /health` | `status = ok`, BD ok, modelo cargado | Igual al esperado | Aprobada (A1) |
| PI-14 | `test_health_and_errors.py::test_swagger_documents_all_required_endpoints` | Documentación OpenAPI | `/docs`, `/openapi.json` | Los 8 endpoints básicos documentados | Igual al esperado | Aprobada (A1) |
| PI-15 | `test_health_and_errors.py::test_unhandled_errors_return_generic_message` | Error 500 seguro | Excepción con «detalle-sensible-123» | 500 genérico sin el detalle | Igual al esperado | Aprobada (A1) |
| PI-16 | `test_health_and_errors.py::test_unknown_route_returns_404` | Ruta inexistente | `/api/does-not-exist` | 404 | 404 | Aprobada (A1) |
| PI-17 | `test_health_and_errors.py::test_cors_allows_configured_frontend_origin` | CORS permitido | Preflight desde `localhost:5173` | Cabecera `allow-origin` | Presente | Aprobada (A1) |
| PI-18 | `test_health_and_errors.py::test_cors_rejects_unknown_origin` | CORS rechazado | Origen `malicioso.example` | Sin `allow-origin` | Ausente | Aprobada (A1) |
| PI-19 | `test_history_and_stats.py::test_history_is_stored_and_listed` | Listado | 3 análisis | `total = 3`, orden descendente | Igual al esperado | Aprobada (A1) |
| PI-20 | `test_history_and_stats.py::test_history_pagination` | Paginación | `page_size = 2` | 2 páginas sin repetidos | Igual al esperado | Aprobada (A1) |
| PI-21 | `test_history_and_stats.py::test_history_search_and_filter` | Búsqueda y filtros | «Project meeting»; `result` | 1 resultado; filtros correctos | Igual al esperado | Aprobada (A1) |
| PI-22 | `test_history_and_stats.py::test_history_invalid_parameters` | Parámetros inválidos | `page = 0`, `page_size = 500`, `result = spam` | 422 | 422 | Aprobada (A1) |
| PI-23 | `test_history_and_stats.py::test_detail_and_delete` | Detalle y borrado | Id existente | Detalle; 204; luego 404 | Igual al esperado | Aprobada (A1) |
| PI-24 | `test_history_and_stats.py::test_stats_empty_state` | Estadísticas vacías | `days = 7` sin datos | Ceros, 7 días | Igual al esperado | Aprobada (A1) |
| PI-25 | `test_history_and_stats.py::test_stats_are_computed_from_database` | Estadísticas calculadas | 3 análisis | Coincidencia con el historial | Igual al esperado | Aprobada (A1) |
| PI-26 | `test_history_and_stats.py::test_stats_parameter_validation` | Validación | `days = 0`, `tz_offset = 5000` | 422 | 422 | Aprobada (A1) |
| PI-27 | `test_users.py::test_register_and_login_with_email` | Registro y login | Cuenta «Ana» | 201; login sin distinguir mayúsculas; contraseña no guardada en claro | Igual al esperado | Aprobada (A1) |
| PI-28 | `test_users.py::test_register_validation` (4 casos) | Validación del registro | Contraseña corta, correo inválido, nombre vacío, `admin` | 422 con el mensaje | 4/4 correctos | Aprobada (A1) |
| PI-29 | `test_users.py::test_register_duplicate_email` | Correo duplicado | Mismo correo dos veces | 409 | 409 | Aprobada (A1) |
| PI-30 | `test_users.py::test_users_only_see_their_own_data` | Aislamiento | Dos usuarios | Cada uno ve, consulta y borra solo lo suyo (404 en lo ajeno) | Igual al esperado | Aprobada (A1) |
| PI-31 | `test_users.py::test_only_admin_can_change_google_setup` | Permisos de administrador | Usuario normal en `/setup/google` | 403 | 403 | Aprobada (A1) |
| PI-32 | `test_users.py::test_providers_endpoint` | Proveedores | Con y sin Google | `{google: true}` / `false`; `/google/start` 400 | Igual al esperado | Aprobada (A1) |
| PI-33 | `test_users.py::test_sign_in_with_google_creates_account_and_session` | «Continuar con Google» | Google simulado | Redirección con `#token`; cuenta creada y sin duplicados | Igual al esperado | Aprobada (A1) |
| PI-34 | `test_users.py::test_google_login_links_existing_email_account` | Enlazar cuenta existente | Mismo correo registrado | El mismo `id` | Igual al esperado | Aprobada (A1) |
| PI-35 | `test_users.py::test_google_login_errors_return_to_login_page` | Cancelación | `error = access_denied` | Redirección a `/login?error=` | Igual al esperado | Aprobada (A1) |
| PI-36 | `test_setup_compose.py::test_setup_status_first_time` | Estado inicial | Sin credenciales | `google_configured = false` y URI correctas | Igual al esperado | Aprobada (A1) |
| PI-37 | `test_setup_compose.py::test_setup_saves_verified_credentials_encrypted` | Guardar las credenciales | ID y secreto ficticios válidos para el simulador | Secreto cifrado; ID enmascarado; uso sin reiniciar | Igual al esperado | Aprobada (A1) |
| PI-38 | `test_setup_compose.py::test_setup_rejects_wrong_secret_without_saving` | Secreto incorrecto | Secreto erróneo | 400, no se guarda | Igual al esperado | Aprobada (A1) |
| PI-39 | `test_setup_compose.py::test_setup_validates_format` (2 casos) | Formato | ID sin dominio; secreto corto | 422 | 2/2 correctos | Aprobada (A1) |
| PI-40 | `test_setup_compose.py::test_setup_delete_credentials` | Borrar las credenciales | `DELETE /setup/google` | 204; queda sin configurar | Igual al esperado | Aprobada (A1) |
| PI-41 | `test_setup_compose.py::test_setup_requires_login` | Protección | Sin token | 401 | 401 | Aprobada (A1) |

### 11.5 Pruebas de Gmail (Gmail API y OAuth simulados)

| ID | Prueba | Objetivo | Datos de entrada | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|---|
| GM-01 | `test_mailbox.py::test_status_without_google_configuration` | Sin configuración | `/mailbox/status`, `/google/start` | `configured = false`; 400 | Igual al esperado | Aprobada (A1) |
| GM-02 | `test_mailbox.py::test_start_returns_google_consent_url` | URL de consentimiento | `POST /google/start` | `accounts.google.com`, scopes, `offline`, S256, `redirect_uri` | Igual al esperado | Aprobada (A1) |
| GM-03 | `test_mailbox.py::test_callback_links_account_and_stores_token_encrypted` | Vincular la cuenta | Código válido simulado | 307 `gmail=vinculado`; token cifrado; cuenta enmascarada | Igual al esperado | Aprobada (A1) |
| GM-04 | `test_mailbox.py::test_callback_rejects_invalid_or_reused_state` | Anti-CSRF | `state` inventado y reutilizado | `gmail=error` | Igual al esperado | Aprobada (A1) |
| GM-05 | `test_mailbox.py::test_callback_handles_cancel_and_missing_permission` | Cancelación y permiso | `access_denied`; scope solo `openid` | Error con el motivo; sin vincular | Igual al esperado | Aprobada (A1) |
| GM-06 | `test_mailbox.py::test_sync_reads_without_modifying_and_labels_only_phishing` | Sincronizar y etiquetar | 2 mensajes simulados | 2 analizados; etiqueta solo a los phishing; solo `addLabelIds`; sin borrar ni mover | Igual al esperado | Aprobada (A1) |
| GM-07 | `test_mailbox.py::test_second_sync_skips_already_analyzed` | Deduplicación | Segunda sincronización | 0 analizados, 2 omitidos | Igual al esperado | Aprobada (A1) |
| GM-08 | `test_mailbox.py::test_expired_permission_asks_to_reconnect` | Permiso caducado | `invalid_grant` | 502; `needs_reauth = true`; se recupera al volver a vincular | Igual al esperado | Aprobada (A1) |
| GM-09 | `test_mailbox.py::test_sync_without_linked_account` | Sin cuenta | `/sync` | 400 | 400 | Aprobada (A1) |
| GM-10 | `test_mailbox.py::test_unlink_revokes_token` | Desvincular | `DELETE /account` | 204; revocación; 404 al repetir | Igual al esperado | Aprobada (A1) |
| GM-11 | `test_mailbox.py::test_mailbox_endpoints_require_login` | Protección | 4 rutas sin token | 401 | 401 | Aprobada (A1) |
| GM-12 | `test_mailbox.py::test_manual_analyses_keep_manual_source` | Origen manual | `/analyze` | `source = manual` | Igual al esperado | Aprobada (A1) |
| GM-13 | `test_mailbox.py::test_gmail_api_disabled_shows_how_to_enable_it` | 403 por API deshabilitada | Respuesta 403 `accessNotConfigured` | Mensaje con el enlace `?project=` | Igual al esperado | Aprobada (A1) |
| GM-14 | `test_language.py::test_sync_does_not_label_unreliable_results` | No etiquetar lo poco fiable | Un mensaje en español y otro en inglés | `unreliable = 1`; el mensaje en español no se modifica | Igual al esperado | Aprobada (A1) |
| GM-15 | `test_language.py::test_compose_in_spanish_does_not_force_confirmation` | Envío en español | Borrador «de riesgo» en español | `requires_confirmation = false`; 201 | Igual al esperado | Aprobada (A1) |
| GM-16 | `test_provenance.py::test_gmail_sync_stores_provenance` | Procedencia en la sincronización | Correo con cabeceras auténticas | `provenance.verdict = verificado` | Igual al esperado | Aprobada (A1) |
| GM-17 | `test_provenance.py::test_sync_backfills_provenance_of_old_analyses` | Completar procedencia antigua | Análisis sin procedencia | Se completa sin reanalizar | Igual al esperado | Aprobada (A1) |
| GM-18 | `test_provenance.py::test_manual_raw_email_includes_provenance` | Procedencia en el análisis manual | PayPal falso pegado | `probable_estafa`; Reply-To detectado | Igual al esperado | Aprobada (A1) |
| GM-19 | `test_setup_compose.py::test_check_analyzes_without_saving` | Revisar sin guardar | `/compose/check` | Resultado; el historial sigue vacío | Igual al esperado | Aprobada (A1) |
| GM-20 | `test_setup_compose.py::test_send_legitimate_message` | Envío legítimo | Para + CC | 201; MIME con From, To, Cc y Subject correctos | Igual al esperado | Aprobada (A1) |
| GM-21 | `test_setup_compose.py::test_duplicate_recipients_are_sent_once` | Duplicados | Destinatarios repetidos | Se envía una sola vez | Igual al esperado | Aprobada (A1) |
| GM-22 | `test_setup_compose.py::test_phishing_like_message_requires_confirmation` | Confirmación de riesgo | Borrador sospechoso | 409 sin envío; 201 con `acknowledge_risk` | Igual al esperado | Aprobada (A1) |
| GM-23 | `test_setup_compose.py::test_send_validation` (4 casos) | Validaciones del envío | Sin destinatarios, dirección inválida, asunto con `\r\nBcc:`, cuerpo en blanco | 422 | 4/4 correctos | Aprobada (A1) |
| GM-24 | `test_setup_compose.py::test_send_requires_linked_gmail` | Requiere Gmail | Sin vincular | 400 | 400 | Aprobada (A1) |
| GM-25 | `test_setup_compose.py::test_send_requires_send_permission` | Requiere `gmail.send` | Scope solo `gmail.modify` | `vinculado_sin_envio`; 400 al enviar | Igual al esperado | Aprobada (A1) |
| GM-26 | `test_setup_compose.py::test_compose_requires_login` | Protección | 3 rutas sin token | 401 | 401 | Aprobada (A1) |
| GM-27 | `test_users.py::test_each_user_links_their_own_gmail` | Gmail por usuario | Dos usuarios | Solo «Ana» vinculada; «Luis» 400 | Igual al esperado | Aprobada (A1) |
| GM-28 | Uso real con Gmail | Funcionamiento con una cuenta real | Cuenta del usuario | Análisis con `source = gmail` | 28 análisis, 1 cuenta, 3 envíos [BD real, solo lectura] | Evidencia de uso; no es una prueba automatizada |
| GM-29 | Etiqueta visible en Gmail real | Comprobar la etiqueta en la cuenta | — | Etiqueta `PhishiGuard/Sospechoso` | **No verificado en esta auditoría** | No ejecutada |

### 11.6 Pruebas de base de datos

| ID | Prueba | Objetivo | Datos de entrada | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|---|
| BD-01 | `test_history_and_stats.py::test_history_persists_after_restart` | Persistencia | Crear un análisis y reiniciar la aplicación | El análisis sigue disponible (200) | Igual al esperado | Aprobada (A1) |
| BD-02 | `test_mailbox.py::test_init_db_migrates_old_database` | Migración | BD antigua con `mailbox_accounts` | Tabla eliminada; `gmail_accounts` creada; columnas nuevas | Igual al esperado | Aprobada (A1) |
| BD-03 | `test_language.py::test_backfill_language_for_old_rows` | Relleno del idioma | Fila sin columna `language` | `language = es` | Igual al esperado | Aprobada (A1) |
| BD-04 | `test_analyze.py::test_privacy_option_does_not_store_body` | Privacidad | `store_body = false` | `body = NULL`, `body_length` correcto, búsqueda sin resultados | Igual al esperado | Aprobada (A1) |
| BD-05 | Inspección del esquema real | Comparar el esquema real con el ORM | `PRAGMA table_info` / `foreign_key_list` | Coincidencia con el ORM | Coincide; sin claves foráneas; faltan índices `user_id` | Hallazgo (A3) |

### 11.7 Pruebas funcionales y de frontend (históricas, H2 y H3)

**H3: prueba E2E** (`frontend/scripts/e2e-ui.mjs`, Microsoft Edge en modo *headless*, base de datos temporal según
`evidence/README.md`). Resultados de `evidence/e2e_results.json`:

| ID | Paso | Resultado registrado | Estado |
|---|---|---|---|
| FE-01 | Sin sesión redirige al login | `/login` | Aprobada (H3) |
| FE-02 | «Continuar con Google» lleva a Google | `accounts.google.com`, scope `openid email profile` | Aprobada (H3) |
| FE-03 | Crear una cuenta y ver solo sus propios datos | Historial propio vacío | Aprobada (H3) |
| FE-04 | Login con contraseña incorrecta | Mensaje de error | Aprobada (H3) |
| FE-05 | Login `admin`/`admin` y configuración inicial | Google ya configurado | Aprobada (H3) |
| FE-06 | Asistente para vincular Gmail | Redirección a Google con `gmail.modify` + `gmail.send` y PKCE S256 | Aprobada (H3) |
| FE-07 | Retorno desde Google con error | Se muestra el motivo | Aprobada (H3) |
| FE-08 | Retorno «vinculado» falso | No se muestra éxito | Aprobada (H3) |
| FE-09 | Dashboard vacío | Estado vacío | Aprobada (H3) |
| FE-10 | Validación del formulario | Mensajes visibles, sin petición | Aprobada (H3) |
| FE-11 | Analizar el ejemplo sospechoso | PHISHING, P = 0,9444, alto | Aprobada (H3) |
| FE-12 | Analizar el ejemplo legítimo | LEGÍTIMO, P = 0,01, bajo | Aprobada (H3) |
| FE-13 | Correo completo sin guardar el cuerpo | PHISHING 0,9444; remitente extraído; `body_stored = false` | Aprobada (H3) |
| FE-14 | Historial: listado, búsqueda y filtro | 3 filas; búsqueda «Thursday» 1; filtro phishing 2 | Aprobada (H3) |
| FE-15 | Eliminar un registro | Total 4 → 3 | Aprobada (H3) |
| FE-16 | Estadísticas | Carga correcta | Aprobada (H3) |
| FE-17 | Dashboard con datos | Carga correcta | Aprobada (H3) |
| FE-18 | Modelo de IA | Métricas reales | Aprobada (H3) |
| FE-19 | Configuración | Aviso de credenciales; botón «Vincular Gmail» | Aprobada (H3) |
| FE-20 | Redactar sin Gmail | «Vincule su Gmail para enviar correos» | Aprobada (H3) |
| FE-21 | Modo oscuro | Clase `dark` aplicada | Aprobada (H3) |
| FE-22 | Vista móvil | Captura tomada | Aprobada (H3) |
| FE-23 | Cerrar sesión | Sesión eliminada | Aprobada (H3) |

**H2: `check:api`** (`evidence/check_api_resultados.txt`): 9/9 comprobaciones correctas.

1. 401 sin sesión.
2. Login.
3. `/health` y cabecera CORS.
4. `/stats`.
5. `/analyses`.
6. `/model/info`.
7. `/model/metrics` (accuracy 0,9823).
8. `/mailbox/status`.
9. `POST /analyze` + `GET` + `DELETE`.

**Frontend en esta auditoría (A2):** `vite build` correcto. **No existen** pruebas unitarias de componentes de React:
no hay Jest, Vitest ni Testing Library en `package.json`.

### 11.8 Pruebas no ejecutadas o no verificables

- H2 y H3 no se volvieron a ejecutar (motivo en la sección 11.1). La versión actual de `e2e-ui.mjs`, adaptada al nuevo diseño, no tiene ninguna ejecución registrada.
- No hay pruebas de carga ni de rendimiento de la API.
- La vinculación y la sincronización con una cuenta real **no están automatizadas**. La única evidencia es la base de datos real (GM-28).

### 11.9 Verificaciones de la auditoría (A3, solo lectura)

| Verificación | Resultado |
|---|---|
| SHA-256 de `phishing_model.joblib` frente a `model_metadata.json` | Coincide |
| SHA-256 de `Phishing_Email.csv` frente a `dataset_report.json` | Coincide |
| Registros del CSV original | 18 650 (16 nulos y 3 vacíos en `Email Text`; 533 `empty`) |
| `emails_clean.csv` | 17 521 (10 978 / 6 543); 0 nulos; 0 duplicados |
| `test_split.csv` | 3 505 (2 196 / 1 309) |
| Reevaluación del modelo | accuracy 0,9823; precision 0,9837; recall 0,9687; F1 0,9761; ROC AUC 0,9974; FP 21; FN 41; matriz [[2175, 21], [41, 1268]]; **coincide con `metrics.json`** |
| Predicción de los correos de demostración | sospechoso phishing 0,9444 alto (31 términos); legítimo 0,0100 bajo (30 términos) |
| Correos sintéticos en español | sospechoso phishing 0,7987; legítimo **phishing 0,5814** (error); ambos `reliable = false` |

---

## 12. Resultados preliminares

### 12.1 Funcionamiento general

- **Backend:** las 142 pruebas pasan (A1) y la API carga el modelo verificado.
- **Frontend:** compila correctamente (A2).
- **Recorrido completo** (inicio de sesión → análisis → historial → estadísticas → modelo → configuración → redactar → cierre de sesión): verificado por la prueba E2E histórica (H3, 23/23).

### 12.2 Clasificación de correos

| Caso | Resultado | Origen |
|---|---|---|
| Correo sintético sospechoso (PayPal falso) | PHISHING, P = 0,9444, riesgo alto | [Guardado] H4 y [Auditoría] A3 |
| Correo sintético legítimo (reunión de proyecto) | LEGÍTIMO, P = 0,0100, riesgo bajo | [Guardado] H4 y [Auditoría] A3 |
| Correo sintético sospechoso en español | PHISHING, P = 0,7987 (marcado poco fiable) | [Guardado] H5 y [Auditoría] A3 |
| Correo sintético legítimo en español | **PHISHING (error)**, P = 0,5814 (marcado poco fiable) | [Guardado] H5 y [Auditoría] A3 |

### 12.3 Rendimiento del modelo

Sobre 3 505 correos de prueba: accuracy 0,9823, precision 0,9837, recall 0,9687, F1 0,9761, 21 FP y 41 FN
(sección 6). El resultado se reprodujo en la auditoría.

### 12.4 Integración entre módulos

- **Análisis manual:** el resultado aparece de inmediato en el Historial, el Dashboard y las Estadísticas, porque todos consultan la misma tabla y se actualizan cada 30 s.
- **Gmail:** sus análisis aparecen en el Historial con la insignia «Gmail» y el filtro `source = gmail`.
- **Envíos:** se registran en `sent_messages`.
- **Modelo único:** el mismo modelo atiende el análisis manual, Gmail y la redacción (`dependencies.get_predictor`).

### 12.5 Persistencia

La persistencia entre reinicios está verificada (BD-01). Contenido actual de la base real [BD real, solo lectura]:

| Indicador | Valor |
|---|---|
| Usuarios | 2 (1 administrador, 1 cuenta de Google) |
| Análisis | 28, todos `source = gmail` (22 phishing, 6 legítimos) |
| Correos enviados | 3 |
| Cuentas de Gmail | 1 |
| Configuraciones | 2 |

### 12.6 Gmail en uso real [BD real, solo lectura]

| Indicador | Valor |
|---|---|
| Análisis de Gmail | 28 |
| Idioma | `es` 19, `otro` 4, `en` 3, `desconocido` 2 → **23 de 28 (82 %) quedan marcados como poco fiables** |
| Veredicto de procedencia (27 con procedencia) | `verificado` 21, `sospechoso` 5, `sin_senales` 1 |

Estos datos muestran la limitación principal: el modelo clasificó 22 de los 28 como phishing, pero la mayoría de esos
correos no están en inglés. El análisis de procedencia, en cambio, verificó la autenticidad de 21 remitentes. El
reporte no afirma cuál es la clase real de esos 28 correos, porque **no están etiquetados manualmente**.

### 12.7 Tiempo de respuesta [Auditoría]

Mediciones en el equipo de desarrollo (Windows, Python 3.14.4), sin red:

| Medición | Valor |
|---|---|
| Carga verificada del modelo (SHA-256 + `joblib.load`) | 0,33 s |
| Predicción individual con explicación (`PhishingPredictor.predict`), mediana de 50 ejecuciones | ≈ 1,03–1,05 ms por correo |
| Predicción en lote de los 3 505 correos de prueba | 1,67 s (≈ 0,48 ms por correo) |
| Suite pytest completa | 13,93 s |
| Entrenamiento [Guardado] | Validación cruzada: 87,7 s (LR) y 94,9 s (NB); ajuste final: 64,4 s (LR) y 59,2 s (NB) |

**No se midió** el tiempo de extremo a extremo de la API (red, base de datos, procedencia con consultas externas de
hasta 4 s cada una) ni el de la sincronización de Gmail.

---

## 13. Dificultades y limitaciones

### 13.1 Dificultades documentadas durante el desarrollo

| Dificultad | Solución | Evidencia |
|---|---|---|
| 533 filas `empty` con etiquetas contradictorias y 577 duplicados | Eliminación documentada | `ml/dataset.py`, `docs/dataset.md` |
| Un texto de 17 036 692 caracteres | Truncado a 20 000 | `ml/preprocessing.py`, `docs/dataset.md` |
| Riesgo de ejecutar código al deserializar con pickle | Verificación SHA-256 previa | `ml/model_store.py`, IA-02 |
| Falsos positivos reales en español (Yape/BCP, avisos de Google) | Detector de idioma; no se etiqueta lo poco fiable | `ml/language.py` (docstring), `docs/informe_tecnico_hito2.md` §11, GM-14 |
| Primera versión con contraseñas de aplicación de Gmail, demasiado compleja | Migración a OAuth 2.0 y eliminación de la tabla `mailbox_accounts` | `database.py` (comentario «Versión anterior…»), BD-02 |
| Bases de datos de versiones anteriores | Migración `_ADDED_COLUMNS` y asignación al administrador | `database.py`, `user_service.ensure_admin` |
| 403 de Google con la Gmail API deshabilitada | Mensaje con el enlace para habilitarla | `google_client._forbidden_message`, GM-13 |
| Google no entrega `refresh_token` o lo invalida (7 días en modo prueba) | `prompt=consent`, `access_type=offline`, `needs_reauth` | `google_client.py`, GM-08 |
| Comprobar las credenciales OAuth sin intervención del usuario | Canje de un código ficticio (`invalid_grant` frente a `invalid_client`) | `google_client.verify_client_credentials`, PI-37/38 |
| Destinatarios duplicados en el envío | Deduplicación | `schemas/compose.py`, GM-21 |
| Inyección de cabeceras en el asunto | Rechazo de saltos de línea | `schemas/compose.py`, GM-23 |
| Zona horaria en SQLite | UTC sin `tzinfo` y `tz_offset` del cliente | `models/analysis.py`, `stats_service.py` |
| Tailwind 4 y aviso de obsolescencia de `httpx` | `@utility`; uso de `httpx2` | `index.css`, `requirements.txt`, `docs/informe_tecnico_hito2.md` §11 |
| Ventanas modales recortadas por `transform` | `createPortal` en `document.body` | Comentario en `components/ui.jsx` |
| Capturas E2E durante animaciones | Espera de animaciones (`settleCharts`) | `frontend/scripts/e2e-ui.mjs` |

### 13.2 Limitaciones del dataset

- Está **solo en inglés** (`dataset_report.json`).
- La clase «Phishing Email» mezcla spam publicitario y fraude (`evidence/limitaciones.json`).
- **Sesgo de origen:** los términos más fuertes hacia «legítimo» incluyen `enron`, `vince` y `linguistics` [Auditoría, coeficientes]. El modelo puede depender de rasgos propios de las fuentes del dataset.
- No tiene fechas ni remitentes, de modo que el remitente no se usa en la predicción (`build_model_input`).
- La licencia no está verificada en Kaggle (`docs/dataset.md`).

### 13.3 Falsos positivos y falsos negativos

- **En prueba:** 21 FP (0,96 %) y 41 FN (3,13 %). Los 62 errores **no se han analizado individualmente** (pendiente).
- **En uso real:** el informe previo documenta que las notificaciones en español de Yape/BCP y un aviso de almacenamiento de Google se clasificaron como phishing (93 %–95 %), con palabras vacías del español como términos dominantes (`docs/informe_tecnico_hito2.md` §11). La auditoría no relee esos correos.

### 13.4 Limitaciones del modelo

- Las probabilidades no están calibradas.
- Los umbrales del 30 % y el 70 % son una convención del prototipo.
- Las explicaciones describen pesos lineales, no causas. Por ejemplo, `urltoken` empuja hacia «legítimo».
- No hay búsqueda de hiperparámetros: `C = 10` y `alpha = 0,1` son fijos en `ml/training.py`.
- No se usan características técnicas del mensaje; la procedencia es heurística y separada.

### 13.5 Problemas y restricciones de Gmail y de la autenticación

- La app de Google no está verificada: límite de 100 usuarios, advertencia de app no verificada y, en modo prueba, caducidad del permiso a los 7 días.
- La sincronización solo funciona con el backend encendido. Revisa la bandeja de entrada de los últimos 7 días, como máximo 25 mensajes y sin paginación.
- El estado en memoria (`OAuthStateStore`, `LoginThrottle`, `mailbox_last_sync`) se pierde al reiniciar.
- La sesión es un token HMAC propio guardado en `localStorage`, que no se puede revocar antes de que caduque (8 h).
- Las credenciales predeterminadas `admin`/`admin` siguen activas en este entorno: no existe `backend/.env`, y la interfaz lo advierte.
- No hay recuperación de contraseña, verificación del correo al registrarse ni gestión de usuarios.

### 13.6 Funcionalidades incompletas o con observaciones

- No hay botón para `DELETE /api/setup/google`.
- No existe asistencia de redacción: el módulo Redactar solo clasifica y envía.
- La ruta `/modelo` y `/api/model/*` son accesibles para cualquier usuario autenticado; solo se oculta el enlace.
- La base de datos no declara claves foráneas, y la base real no tiene índices en `user_id`.
- El cuerpo de los correos de Gmail se guarda en texto plano (`STORE_EMAIL_BODY=true` por defecto).
- **Documentación desactualizada respecto al código:**
  - `README.md` y `docs/vincular_gmail.md` dicen «sin SPF/DKIM/DMARC», pero ahora existe `provenance_service.py`;
  - `README.md` describe «models/: tabla analyses» (hay cinco tablas) y habla de «un único administrador» en las limitaciones (el sistema es multiusuario);
  - `backend/.env.example` muestra `MAILBOX_SYNC_INTERVAL_MINUTES=0`, cuando el valor predeterminado es 5.
- **Evidencias desactualizadas:**
  - `evidence/pytest_resultados.txt` registra 141 pruebas (hoy son 142);
  - `evidence/e2e_resultados.txt` (21 pasos) es anterior a `e2e_results.json` (23 pasos);
  - las capturas de `evidence/screenshots/` son **anteriores al rediseño visual** del 04/11/2026.

---

## 14. Actividades pendientes

### 14.1 Correcciones necesarias (antes de la entrega o de la defensa)

| Actividad pendiente | Prioridad | Justificación | Módulo afectado |
|---|---|---|---|
| Regenerar las capturas con el diseño actual (sección 15) | **Alta** | Las de `evidence/screenshots/` muestran el diseño anterior | Evidencias / informe |
| Ejecutar `npm run test:e2e` contra una base de datos temporal y actualizar `evidence/` | **Alta** | El script se adaptó al rediseño y no se ha vuelto a ejecutar | Frontend / pruebas |
| Actualizar `evidence/pytest_resultados.txt` (142 pruebas) | **Alta** | El archivo actual registra 141 | Pruebas |
| Corregir `README.md`, `docs/vincular_gmail.md` y `.env.example` | **Alta** | Contradicen el código (sección 13.6) | Documentación |
| Cambiar las credenciales `admin`/`admin` en `backend/.env` para la demostración | **Alta** | Son las predeterminadas | Autenticación |
| Crear los índices de `user_id` en la base migrada | Media | Rendimiento de las consultas por usuario | Base de datos |
| Restringir `/modelo` y `/api/model/*` a administradores, si esa es la política deseada | Media | Coherencia con la interfaz (solo el administrador ve el enlace) | Modelo de IA |
| Añadir el botón para borrar las credenciales de Google | Baja | El endpoint ya existe | Configuración |

### 14.2 Mejoras futuras

| Actividad pendiente | Prioridad | Justificación | Módulo afectado |
|---|---|---|---|
| Reentrenar con un dataset en español (y de phishing de credenciales) | **Alta** | 82 % de los correos reales no están en inglés | Modelo de IA |
| Analizar los 62 errores de prueba (21 FP y 41 FN) | Alta | Comprender los fallos del modelo | Modelo de IA |
| Calibrar las probabilidades (`CalibratedClassifierCV`) y ajustar el umbral con la curva precisión-recall | Media | Los umbrales actuales son una convención | Modelo de IA |
| Búsqueda de hiperparámetros (`GridSearchCV`) | Media | `C` y `alpha` son fijos | Modelo de IA |
| Mitigar el sesgo de origen (`enron`, `vince`, `linguistics`) | Media | Mejora la generalización | Dataset / modelo |
| Retroalimentación del usuario («no es phishing») para reentrenar | Media | No existe | Historial / modelo |
| Paginación y sincronización incremental (`historyId`) en Gmail | Media | Hoy se revisan como máximo 25 mensajes | Gmail |
| Persistir el estado OAuth, el bloqueo de inicio de sesión y la última sincronización | Media | Se pierden al reiniciar | Backend |
| Declarar `ForeignKey` y `relationship()`; migraciones con Alembic | Media | Integridad referencial | Base de datos |
| Cifrar u omitir los cuerpos importados de Gmail; política de retención | Media | Privacidad | Gmail / BD |
| Revocación de sesiones, recuperación de contraseña y verificación del correo | Media | Seguridad | Autenticación |
| Exportar el historial y borrar en bloque | Baja | Usabilidad | Historial |
| Pruebas unitarias de componentes de React | Baja | No existen | Frontend |
| Integración continua y despliegue con HTTPS | Baja | No existen | Infraestructura |
| Verificación de la app ante Google | Baja | Solo si se superan 100 usuarios | Gmail |

---

## 15. Evidencias para el informe

**Recomendaciones generales:**

- Tome las capturas con el diseño actual.
- Para los análisis de ejemplo, use una **base de datos temporal**, como en la prueba E2E (`evidence/README.md`): ejecute el backend con `DATABASE_URL` apuntando a un archivo en `%TEMP%`.
- **Nunca capture:** `backend/.env`, `backend/.secret_key`, el secreto del cliente de Google, la consola del navegador ni el `localStorage` (contiene el token de sesión).

| # | Nombre sugerido | Página / lugar | Qué debe mostrarse | Qué demuestra | ¿Ocultar datos personales? |
|---|---|---|---|---|---|
| 1 | `E01_login.png` | `/login` | «Continuar con Google», pestañas Iniciar sesión / Crear cuenta | Autenticación | No (sin datos) |
| 2 | `E02_backend_modelo_cargado.png` | Terminal de `uvicorn` + `http://localhost:8000/api/health` | Log «Modelo cargado: Regresión Logística» y `model_loaded: true` | El modelo se carga verificado | No |
| 3 | `E03_swagger.png` | `http://localhost:8000/docs` | Lista de endpoints | API REST | No |
| 4 | `E04_dashboard.png` | `/` | 4 indicadores, actividad, dona, análisis recientes | Interfaz con datos | **Sí**: asuntos y remitentes reales, o use la BD temporal |
| 5 | `E05_analisis_phishing.png` | `/analizar` → «Ejemplo sospechoso» → «Analizar con IA» | PHISHING, P = 94,4 %, riesgo alto, términos, panel de procedencia | Clasificación real de phishing | No (correo sintético) |
| 6 | `E06_analisis_legitimo.png` | `/analizar` → «Ejemplo legítimo» | LEGÍTIMO, P = 1,0 %, riesgo bajo, términos | Clasificación real de un correo legítimo | No |
| 7 | `E07_correo_completo_procedencia.png` | `/analizar`, modo «Correo completo» | Panel de procedencia (SPF/DKIM/DMARC, IP, país) | Análisis heurístico complementario | **Sí**, si usa un correo real (direcciones, IP) |
| 8 | `E08_aviso_idioma.png` | `/analizar` con un texto en español | Aviso «poco fiable» | Limitación conocida y su mitigación | No (texto sintético) |
| 9 | `E09_historial.png` | `/historial` con búsqueda y filtro | Tabla, insignias, paginación | Persistencia y consulta | **Sí** con datos reales |
| 10 | `E10_detalle_analisis.png` | Modal de detalle | Explicación y procedencia guardadas | Recuperación desde la BD | **Sí** con datos reales |
| 11 | `E11_estadisticas.png` | `/estadisticas` (30 días) | Indicadores y 3 gráficas | Agregaciones del backend | No (solo cifras) |
| 12 | `E12_modelo_ia.png` | `/modelo` | Metadatos, métricas, matriz de confusión, comparación NB frente a LR | Modelo entrenado | No |
| 13 | `E13_metrics_json.png` | Editor con `backend/trained_models/metrics.json` | accuracy, precision, recall, F1, matriz | Métricas reales, no inventadas | No |
| 14 | `E14_matriz_confusion.png` | `backend/trained_models/confusion_matrix.png` | Matriz 2 × 2 | Resultado de la evaluación | No |
| 15 | `E15_entrenamiento.png` | Terminal con `python -m scripts.train_model`, o `evidence/entrenamiento_log.txt` | Validación cruzada de ambos modelos y modelo seleccionado | Entrenamiento reproducible | No |
| 16 | `E16_dataset_report.png` | `backend/data/processed/dataset_report.json` | 18 650 → 17 521, distribución de clases | Preparación de datos | No |
| 17 | `E17_pytest.png` | Terminal: `python -m pytest -v` en `backend/` | «142 passed» | Pruebas automatizadas | No |
| 18 | `E18_vincular_gmail.png` | Modal «Vincular su cuenta de Gmail» → pantalla de consentimiento de Google | Permisos solicitados | OAuth 2.0 | **Sí**: oculte su dirección de Gmail |
| 19 | `E19_gmail_vinculado.png` | `/configuracion` → «Gmail vinculado» | Cuenta enmascarada, etiqueta, frecuencia, resumen de la sincronización | Integración Gmail funcionando | Revisar (la cuenta ya aparece enmascarada) |
| 20 | `E20_etiqueta_gmail.png` | Gmail web | Etiqueta `PhishiGuard/Sospechoso` y un correo etiquetado | Etiquetado real | **Sí**: oculte remitentes, asuntos y su dirección |
| 21 | `E21_historial_gmail.png` | `/historial` filtrado por origen «Gmail» | Insignias «Gmail» y «Poco fiable» | Análisis automático registrado | **Sí** |
| 22 | `E22_redactar_aviso.png` | `/redactar` con un texto de tipo phishing en inglés → «Revisar con IA» | Aviso, casilla de confirmación, «Enviar de todos modos» | Revisión de IA antes de enviar | **Sí**: oculte los destinatarios |
| 23 | `E23_enviado.png` | Ventana verde «enviado» | Confirmación del envío | Envío con la Gmail API | **Sí**: oculte los destinatarios |
| 24 | `E24_movil.png` | Cualquier página a 390 px de ancho | Barra inferior de navegación | Diseño adaptable | Según el contenido |

---

## 16. Diagramas obligatorios

Todos los diagramas se construyeron solo con componentes, archivos y funciones que existen en el código.

### 16.1 Arquitectura general del sistema

```mermaid
flowchart LR
    U["Usuario<br/>(navegador)"]

    subgraph FE["Frontend · React 19 + Vite · :5173"]
        PAGES["pages/<br/>Dashboard · Analizar · Redactar<br/>Historial · Estadísticas · Modelo<br/>Configuración · Login"]
        HOOKS["hooks/<br/>useAuth · useAutoRefresh<br/>useTheme · useSettings · useApiStatus"]
        AX["services/api.js<br/>Axios + Bearer"]
        PAGES --> HOOKS
        PAGES --> AX
    end

    subgraph BE["Backend · FastAPI · :8000"]
        MAIN["main.py<br/>CORS · manejo de errores · lifespan"]
        DEP["dependencies.py<br/>require_user · require_admin · get_predictor"]
        RT["routers/<br/>health · auth · analyze · analyses · stats<br/>model · mailbox · compose · setup"]
        SV["services/<br/>analysis · stats · email_parser · provenance<br/>google_client · mailbox · compose · user · auth · setup"]
        ML["ml/<br/>PhishingPredictor · language · model_store"]
        SYNC["Tarea asyncio<br/>periodic_mailbox_sync · 5 min"]
        MAIN --> RT
        RT --> DEP
        RT --> SV
        SV --> ML
        SYNC --> SV
    end

    DB[("SQLite<br/>backend/phishiguard.db")]
    ART[("trained_models/<br/>phishing_model.joblib<br/>model_metadata.json · metrics.json")]
    SCR["scripts/<br/>import_dataset · train_model · evaluate_model"]
    DS[("data/raw/<br/>Phishing_Email.csv")]

    GOA["Google OAuth 2.0<br/>+ OpenID userinfo"]
    GM["Gmail API v1"]
    IPW["ipwho.is"]
    RDAP["rdap.org"]

    U --> PAGES
    AX -- "HTTP JSON" --> MAIN
    SV -- "SQLAlchemy" --> DB
    ML -- "carga verificada SHA-256" --> ART
    DS --> SCR
    SCR --> ART
    SV -- "HTTPS urllib" --> GOA
    SV -- "HTTPS urllib" --> GM
    SV -- "IP del servidor" --> IPW
    SV -- "dominio" --> RDAP
    GOA -.->|"redirección a /api/mailbox/google/callback"| RT
```

### 16.2 Flujo de procesamiento y clasificación de correos

```mermaid
flowchart TD
    IN1["Análisis manual<br/>AnalyzePage.jsx"] --> API1["POST /api/analyze"]
    IN2["Gmail<br/>sync_mailbox"] --> RAW["messages.get format=raw<br/>parse_raw_bytes"]
    IN3["Redactar<br/>ComposePage.jsx"] --> API3["POST /api/compose/check<br/>o /send"]

    API1 --> V{"Pydantic<br/>AnalyzeRequest"}
    V -->|"inválido"| E422["422 sin reflejar la entrada"]
    V -->|"válido"| R{"¿raw_email?"}
    R -->|"sí"| P1["parse_raw_email_with_message<br/>HTML → texto, sin adjuntos"]
    R -->|"no"| PRED
    P1 --> PRED
    RAW --> DEDUP{"¿Message-ID ya analizado<br/>o cuerpo de menos de 10 caracteres?"}
    DEDUP -->|"sí"| SKIP["skipped += 1"]
    DEDUP -->|"no"| PRED
    API3 --> PRED

    subgraph IA["Modelo de IA · ml/predictor.py"]
        PRED["build_model_input<br/>asunto + cuerpo"] --> CL["clean_text<br/>urltoken · emailtoken · numtoken"]
        CL --> TF["TfidfVectorizer<br/>50 000 términos, 1-2 gramas"]
        TF --> LR["LogisticRegression<br/>p = σ(wᵀx + b)"]
        LR --> TH["p ≥ 0,5 → phishing<br/>riesgo bajo / medio / alto"]
        TH --> EX["Contribuciones xⱼ·wⱼ<br/>6 términos por clase"]
    end

    EX --> LANG["Heurística: detect_language<br/>reliable = en o desconocido"]
    LANG --> OUT{"Origen"}
    OUT -->|"manual o Gmail"| PROV["Heurística: build_provenance<br/>SPF/DKIM/DMARC · IP · dominio · frases"]
    PROV --> SAVE[("INSERT analyses<br/>source = manual o gmail")]
    SAVE --> LBL{"Gmail: phishing<br/>y reliable?"}
    LBL -->|"sí"| TAG["messages.modify<br/>PhishiGuard/Sospechoso"]
    OUT -->|"redactar"| CONF{"phishing y reliable<br/>sin acknowledge_risk?"}
    CONF -->|"sí"| E409["409: exige confirmación"]
    CONF -->|"no"| SEND["messages.send<br/>INSERT sent_messages"]
```

### 16.3 Entrenamiento del modelo de IA

```mermaid
flowchart TD
    A["Dataset<br/>Phishing_Email.csv · 18 650"] --> B["Preprocesamiento de datos<br/>prepare_dataset: −1 129 registros"]
    B --> C["emails_clean.csv · 17 521"]
    C --> D["train_test_split 80/20<br/>estratificado · random_state=42"]
    D --> TR["Entrenamiento · 14 016"]
    D --> TE["Prueba · 3 505<br/>test_split.csv"]

    TR --> V1["Vectorización TF-IDF (clean_text)<br/>+ MultinomialNB(alpha=0.1)"]
    TR --> V2["Vectorización TF-IDF (clean_text)<br/>+ LogisticRegression(C=10, liblinear)"]
    V1 --> CV1["StratifiedKFold 5<br/>F1 = 0,9658 ± 0,0041"]
    V2 --> CV2["StratifiedKFold 5<br/>F1 = 0,9781 ± 0,0022"]
    CV1 --> SEL{"select_best<br/>mayor F1 de phishing<br/>si la diferencia es menor que 0,005 → mayor precisión"}
    CV2 --> SEL
    SEL -->|"Regresión Logística"| FIT["Entrenamiento final<br/>fit con 14 016 correos"]
    FIT --> SAVE["Modelo guardado<br/>phishing_model.joblib + SHA-256<br/>model_metadata.json · training_report.json"]
    SAVE --> EV["Evaluación<br/>evaluate_model · load_verified_model"]
    TE --> EV
    EV --> MET["metrics.json · confusion_matrix.png<br/>accuracy 0,9823 · F1 0,9761 · FP 21 · FN 41"]
    MET --> API["Backend: load_model_state al iniciar"]
```

### 16.4 Diagrama entidad-relación

Las relaciones son **lógicas** (columna `user_id`): el esquema no declara restricciones `FOREIGN KEY` (sección 7.3).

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
        VARCHAR result "phishing o legitimo"
        FLOAT phishing_probability
        VARCHAR risk_level "bajo, medio o alto"
        VARCHAR model_name "100"
        TEXT explanation "JSON"
        VARCHAR source "manual o gmail"
        VARCHAR message_id "500, deduplicación"
        VARCHAR language "en, es, otro o desconocido"
        TEXT provenance "JSON heurístico"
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

### 16.5 Diagrama de secuencia del análisis manual

```mermaid
sequenceDiagram
    actor U as Usuario
    participant FE as AnalyzePage.jsx
    participant AX as api.js (Axios)
    participant API as FastAPI /api/analyze
    participant DEP as require_user / get_predictor
    participant SVC as analysis_service
    participant EP as email_parser
    participant M as PhishingPredictor
    participant PRV as provenance_service
    participant DB as SQLite (analyses)

    U->>FE: Completa el formulario y pulsa «Analizar con IA»
    FE->>FE: validate() en el cliente (longitudes, formato del remitente)
    FE->>AX: api.analyze(payload)
    AX->>API: POST /api/analyze (Bearer)
    API->>DEP: Verificar el token HMAC y el modelo cargado
    alt Token inválido
        DEP-->>AX: 401
    else Modelo no disponible
        DEP-->>AX: 503
    end
    API->>API: Validación Pydantic AnalyzeRequest
    API->>SVC: analyze_email(...)
    opt raw_email
        SVC->>EP: parse_raw_email_with_message
        EP-->>SVC: remitente, asunto, cuerpo y mensaje MIME
    end
    SVC->>M: predict(asunto, cuerpo)
    M-->>SVC: resultado, p, riesgo, explicación, idioma, reliable
    SVC->>PRV: build_provenance(mensaje, remitente, cuerpo)
    PRV-->>SVC: veredicto y señales
    SVC->>DB: INSERT INTO analyses (source = manual)
    DB-->>SVC: id
    SVC-->>API: Analysis
    API-->>AX: 201 AnalyzeResponse
    AX-->>FE: resultado
    FE-->>U: Etiqueta, ProbabilityMeter, ProvenancePanel, ExplanationPanel
    Note over FE,DB: Historial, Dashboard y Estadísticas leen el mismo registro (GET /api/analyses, /api/stats)
```

### 16.6 Diagrama de secuencia de la integración con Gmail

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
    API-->>FE: authorization_url (gmail.modify + gmail.send, PKCE S256)
    FE->>G: Redirección del navegador
    U->>G: Elige la cuenta, se verifica y concede los permisos
    G->>API: GET /api/mailbox/google/callback?code&state
    API->>API: consume(state) de un solo uso
    API->>G: POST /token (code + code_verifier)
    G-->>API: access_token, refresh_token, scope
    API->>GM: GET /profile
    GM-->>API: emailAddress
    API->>DB: INSERT gmail_accounts (refresh_token cifrado con Fernet)
    API-->>FE: 307 /configuracion?gmail=vinculado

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

## 17. Referencias técnicas

Solo se incluyen fuentes oficiales o publicaciones verificables relacionadas con las tecnologías, los algoritmos y el
dataset que usa el proyecto.

**Dataset**

1. Cyber Cop (subhajournal). *Phishing Email Detection* [dataset]. Kaggle. <https://www.kaggle.com/datasets/subhajournal/phishingemails>
2. zefang-liu. *phishing-email-dataset* (espejo usado para la descarga). Hugging Face. <https://huggingface.co/datasets/zefang-liu/phishing-email-dataset>

**Algoritmos y Machine Learning**

3. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830. <https://jmlr.org/papers/v12/pedregosa11a.html>
4. scikit-learn. *LogisticRegression*. <https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html>
5. scikit-learn. *TfidfVectorizer*. <https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html>
6. scikit-learn. *Multinomial Naive Bayes* (guía de usuario). <https://scikit-learn.org/stable/modules/naive_bayes.html#multinomial-naive-bayes>
7. scikit-learn. *Cross-validation: evaluating estimator performance*. <https://scikit-learn.org/stable/modules/cross_validation.html>
8. scikit-learn. *Metrics and scoring: quantifying the quality of predictions*. <https://scikit-learn.org/stable/modules/model_evaluation.html>
9. Fan, R.-E., Chang, K.-W., Hsieh, C.-J., Wang, X.-R. y Lin, C.-J. (2008). LIBLINEAR: A Library for Large Linear Classification. *Journal of Machine Learning Research*, 9, 1871–1874. <https://www.jmlr.org/papers/v9/fan08a.html>
10. Manning, C. D., Raghavan, P. y Schütze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press. Capítulos 6 (TF-IDF) y 13 (Naive Bayes). <https://nlp.stanford.edu/IR-book/>
11. Jurafsky, D. y Martin, J. H. *Speech and Language Processing* (3.ª ed., borrador). Capítulos sobre Naive Bayes y Regresión Logística. <https://web.stanford.edu/~jurafsky/slp3/>

**Backend, datos y seguridad**

12. FastAPI. Documentación oficial. <https://fastapi.tiangolo.com/>
13. Pydantic. Documentación oficial. <https://docs.pydantic.dev/>
14. SQLAlchemy 2.0. Documentación oficial. <https://docs.sqlalchemy.org/en/20/>
15. SQLite. Documentación oficial. <https://www.sqlite.org/docs.html>
16. Uvicorn. Documentación oficial. <https://www.uvicorn.org/>
17. pandas. Documentación oficial. <https://pandas.pydata.org/docs/>
18. NumPy. Documentación oficial. <https://numpy.org/doc/>
19. joblib. Documentación oficial. <https://joblib.readthedocs.io/>
20. Python Software Foundation. *pickle* (advertencia de seguridad). <https://docs.python.org/3/library/pickle.html>
21. cryptography. *Fernet (symmetric encryption)*. <https://cryptography.io/en/latest/fernet/>
22. Percival, C. y Josefsson, S. (2016). *RFC 7914: The scrypt Password-Based Key Derivation Function*. <https://www.rfc-editor.org/rfc/rfc7914>

**OAuth, Gmail y autenticación del correo**

23. Hardt, D. (2012). *RFC 6749: The OAuth 2.0 Authorization Framework*. <https://www.rfc-editor.org/rfc/rfc6749>
24. Sakimura, N., Bradley, J. y Agarwal, N. (2015). *RFC 7636: Proof Key for Code Exchange (PKCE)*. <https://www.rfc-editor.org/rfc/rfc7636>
25. Google. *Using OAuth 2.0 for Web Server Applications*. <https://developers.google.com/identity/protocols/oauth2/web-server>
26. Google. *Gmail API — REST reference*. <https://developers.google.com/gmail/api/reference/rest>
27. Google. *Choose Gmail API scopes*. <https://developers.google.com/gmail/api/auth/scopes>
28. Kitterman, S. (2014). *RFC 7208: Sender Policy Framework (SPF)*. <https://www.rfc-editor.org/rfc/rfc7208>
29. Crocker, D., Hansen, T. y Kucherawy, M. (2011). *RFC 6376: DomainKeys Identified Mail (DKIM) Signatures*. <https://www.rfc-editor.org/rfc/rfc6376>
30. Kucherawy, M. y Zwicky, E. (2015). *RFC 7489: Domain-based Message Authentication, Reporting, and Conformance (DMARC)*. <https://www.rfc-editor.org/rfc/rfc7489>
31. Hollenbeck, S. y Newton, A. (2021). *RFC 9083: JSON Responses for the Registration Data Access Protocol (RDAP)*. <https://www.rfc-editor.org/rfc/rfc9083>
32. ipwho.is. Servicio de geolocalización de IP consultado por `provenance_service.py`. <https://ipwho.is/>

**Frontend**

33. React. Documentación oficial. <https://react.dev/>
34. Vite. Documentación oficial. <https://vite.dev/>
35. Tailwind CSS. Documentación oficial. <https://tailwindcss.com/docs>
36. React Router. Documentación oficial. <https://reactrouter.com/>
37. Axios. Documentación oficial. <https://axios-http.com/docs/intro>
38. Recharts. Documentación oficial. <https://recharts.org/>
39. Lucide. Documentación oficial. <https://lucide.dev/>
40. Playwright. Documentación oficial. <https://playwright.dev/>
41. Mermaid. Documentación oficial (diagramas de este reporte). <https://mermaid.js.org/>

**Contexto del problema**

42. Anti-Phishing Working Group (APWG). *Phishing Activity Trends Reports*. <https://apwg.org/trendsreports/>

---

## 18. Verificación final

### 18.1 Lista de control

| Comprobación | Estado |
|---|---|
| Secciones 1 a 17 completas | Sí |
| Diagramas basados en el código (6 obligatorios + 1 de procesamiento de datos) | Sí. Cada nodo corresponde a un archivo, una función o un endpoint existente. La sintaxis se validó con Mermaid 11 (`mermaid.parse`) después de redactar el reporte |
| Archivos que respaldan cada apartado | Indicados en cada sección |
| Sin información sensible | No se incluyen contraseñas, tokens, secretos, `SECRET_KEY` ni direcciones o contenido de correos reales. Los recuentos de la BD real son agregados |
| Proyecto sin modificar | Sí. Solo se creó este archivo. La compilación de control y el JUnit XML se escribieron en una carpeta temporal fuera del proyecto |

### 18.2 Respaldo por apartado

| Sección | Archivos principales |
|---|---|
| 1 | `README.md`, `docs/informe_tecnico_hito2.md`, `backend/app/routers/*`, `frontend/src/pages/*` |
| 2 | `backend/requirements.txt`, `frontend/package.json`, `frontend/vite.config.js`, `backend/.venv` (versiones instaladas) |
| 3 | `backend/app/main.py`, `dependencies.py`, `routers/`, `services/`, `frontend/src/services/api.js`, `App.jsx` |
| 4 | `backend/data/raw/Phishing_Email.csv`, `data/processed/*`, `app/ml/dataset.py`, `app/ml/preprocessing.py`, `scripts/import_dataset.py`, `docs/dataset.md` |
| 5 | `app/ml/training.py`, `predictor.py`, `model_store.py`, `language.py`, `scripts/train_model.py`, `trained_models/model_metadata.json` |
| 6 | `trained_models/metrics.json`, `training_report.json`, `confusion_matrix.png`, `scripts/evaluate_model.py` |
| 7 | `app/database.py`, `app/models/*.py`, `backend/phishiguard.db` (solo lectura) |
| 8 | `frontend/src/pages/*`, `components/*`, `hooks/*`, `backend/app/routers/*`, `services/*` |
| 9 | `services/google_client.py`, `mailbox_service.py`, `mailbox_account_service.py`, `routers/mailbox.py`, `main.py`, `docs/vincular_gmail.md` |
| 10 | `backend/app/routers/*.py`, `backend/app/schemas/*.py`, `frontend/src/services/api.js` |
| 11 | `backend/tests/*.py`, `evidence/*.txt`, `evidence/*.json`, `frontend/scripts/*.mjs` |
| 12 | Ejecuciones A1–A3, `evidence/`, `backend/phishiguard.db` (solo lectura) |
| 13–14 | Código citado, `docs/informe_tecnico_hito2.md` §11–12, `docs/dataset.md` |
| 15 | `evidence/README.md`, páginas del frontend |
| 17 | Sitios oficiales y RFC citados |

### 18.3 Información que no pudo verificarse

1. La **licencia** del dataset en la página original de Kaggle (requiere iniciar sesión; `docs/dataset.md`).
2. Que la etiqueta **`PhishiGuard/Sospechoso` exista en la cuenta real de Gmail** del usuario (requiere abrir esa cuenta).
3. La **clase real** de los 28 correos de Gmail analizados (no están etiquetados manualmente), por lo que no se puede calcular la exactitud en uso real.
4. El funcionamiento de la versión **actual** de la prueba E2E (no se ha ejecutado tras el rediseño).
5. La causa de que el token `http` sobreviva a la sustitución de URL en parte del dataset (sección 5.3 f).
6. El tiempo de respuesta de extremo a extremo de la API y de la sincronización de Gmail.
7. Los casos de uso real con correos de Yape/BCP descritos en `docs/informe_tecnico_hito2.md` §11 se citan de ese documento: la auditoría no leyó el contenido de los correos reales.

---

*Fin del reporte técnico. Este documento sirve de base para el informe académico formal de la EMI en Word y PDF, que
aún no se ha generado.*
