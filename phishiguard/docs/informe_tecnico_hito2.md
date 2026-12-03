# 1. Portada

**PhishiGuard — Sistema Inteligente para la Detección de Correos Electrónicos Phishing mediante Inteligencia Artificial**

Informe técnico · Hito 2: Implementación y Presentación del Prototipo Funcional

| | |
|---|---|
| Asignatura | Inteligencia Artificial |
| Institución | *[completar]* |
| Carrera / semestre | *[completar]* |
| Docente | *[completar]* |
| Integrantes | *[completar]* |
| Fecha | Octubre de 2026 |
| Versión del prototipo | 0.2.0 |

---

# 2. Introducción

El phishing es una técnica de ingeniería social en la que un atacante suplanta a una entidad de confianza para
conseguir que la víctima entregue credenciales, datos financieros o realice una acción perjudicial. El correo
electrónico sigue siendo uno de sus principales vectores, como documentan los informes periódicos del
Anti-Phishing Working Group (APWG).

PhishiGuard es un prototipo funcional que clasifica correos electrónicos como **phishing** o **legítimos** mediante
aprendizaje automático supervisado sobre texto. El sistema incluye una API REST (FastAPI), un modelo entrenado con
un dataset público real (scikit-learn), persistencia del historial (SQLite) y una interfaz web tipo dashboard
(React). Este informe describe únicamente lo que se ha implementado y ejecutado.

# 3. Problema y objetivos

**Problema.** Los usuarios reciben correos fraudulentos difíciles de distinguir de los legítimos. Las reglas
manuales (listas de palabras) son frágiles. Se busca un clasificador que aprenda patrones a partir de ejemplos
etiquetados y que presente su resultado como una estimación probabilística, no como una certeza.

**Objetivo general.** Implementar un prototipo funcional que entrene, evalúe y use un modelo real de clasificación
de texto para detectar correos phishing, integrado en una aplicación web con historial persistente.

**Objetivos específicos.**

1. Importar y preparar un dataset público de correos etiquetados, y documentar cada registro eliminado.
2. Construir un Pipeline de scikit-learn (TF-IDF + clasificador) que no filtre información entre entrenamiento y prueba.
3. Comparar Multinomial Naive Bayes con Regresión Logística y seleccionar el mejor modelo con un criterio que priorice la detección de phishing y considere los falsos positivos.
4. Evaluar el modelo seleccionado con Accuracy, Precision, Recall, F1, matriz de confusión, falsos positivos y falsos negativos, y guardar los resultados en JSON.
5. Exponer el modelo mediante una API REST documentada (Swagger) y guardar cada análisis en SQLite.
6. Desarrollar una interfaz web con dashboard, análisis, historial, estadísticas, información del modelo y configuración.
7. Verificar el sistema con pruebas automatizadas y funcionales.

# 4. Descripción de la solución

El usuario introduce un correo de una de dos formas: con campos separados (remitente, asunto y contenido) o pegando
el correo completo con sus cabeceras. Al pulsar **«Analizar con IA»**:

1. El frontend valida los campos (formato del remitente, longitud mínima y máxima).
2. Envía la petición a `POST /api/analyze`; el backend la vuelve a validar con Pydantic.
3. Si se pegó un correo completo, el backend lo analiza con el módulo `email` de Python: extrae `From`, `Subject` y el cuerpo, convierte el HTML a texto e ignora los adjuntos.
4. El texto (asunto + cuerpo) pasa por el **mismo Pipeline** usado en el entrenamiento: limpieza (`clean_text`) → TF-IDF → Regresión Logística.
5. El modelo devuelve la probabilidad de phishing. Si es ≥ 50 % el correo se clasifica como PHISHING y, si no, como LEGÍTIMO.
6. El nivel de riesgo se asigna según esa probabilidad: bajo (< 30 %), medio (30–70 %) o alto (≥ 70 %).
7. Se genera una explicación basada en los pesos del modelo (ver §5.4).
8. El análisis se guarda en SQLite (opcionalmente sin el cuerpo, por privacidad) y se devuelve al frontend.

La interfaz siempre presenta la probabilidad como «estimada» y advierte que ningún análisis automático garantiza
que un correo sea 100 % seguro.

# 5. Técnica de IA utilizada

## 5.1 Aprendizaje supervisado para clasificación de texto

Se trata de una clasificación binaria supervisada: a partir de pares (texto, etiqueta) el modelo aprende una función
que estima P(phishing | texto).

## 5.2 Representación: TF-IDF

`TfidfVectorizer` convierte cada correo en un vector disperso. El peso de un término *t* en un documento *d* es

\[ \text{tfidf}(t,d) = (1 + \log \text{tf}(t,d)) \cdot \text{idf}(t) \]

(con `sublinear_tf=True`; el vector se normaliza con L2). Configuración usada: unigramas y bigramas
(`ngram_range=(1,2)`), `min_df=2`, `max_df=0.95`, `max_features=50 000`, stop words en inglés y el preprocesador
`clean_text`. Ese preprocesador pasa el texto a minúsculas, decodifica entidades HTML, elimina etiquetas y
sustituye URLs, direcciones de correo y números por los tokens `urltoken`, `emailtoken` y `numtoken`. También
quita símbolos y trunca el texto a 20 000 caracteres.

## 5.3 Clasificadores comparados

- **Multinomial Naive Bayes** (`alpha=0.1`): modelo probabilístico generativo que asume independencia condicional entre términos. Es el modelo inicial de referencia.
- **Regresión Logística** (`C=10`, `solver="liblinear"`, `random_state=42`): modelo lineal discriminativo; estima \( P(y=1\mid x) = \sigma(w^\top x + b) \).

Ambos se envuelven en un `Pipeline([("tfidf", ...), ("clf", ...)])`. En la validación cruzada, el vocabulario y los
pesos IDF se ajustan en cada partición solo con los datos de entrenamiento de esa partición, lo que evita la fuga de
información.

## 5.4 Explicación de cada predicción

Para el modelo seleccionado (Regresión Logística), la contribución de cada término presente en el correo es
`coef_[término] × tfidf(término, correo)`. Se muestran hasta 6 términos que empujan hacia phishing (contribución
positiva) y 6 hacia legítimo (negativa). Para Naive Bayes, el código usa la diferencia de log-probabilidades
condicionadas por clase. La interfaz aclara que son **indicios estadísticos aprendidos del dataset y no una
explicación causal**.

# 6. Datos y proceso de preparación

La documentación completa está en [`dataset.md`](dataset.md). Resumen:

- **Dataset:** *Phishing Email Detection* (`Phishing_Email.csv`), publicado en Kaggle por el usuario «Cyber Cop» y descargado desde su copia en Hugging Face. Licencia GNU LGPL 3.0 según la ficha del espejo. Idioma: inglés.
- **Registros originales:** 18 650 (11 322 «Safe Email», 7 328 «Phishing Email»).
- **Preparación** (`scripts/import_dataset.py` → `app/ml/dataset.py`): detección y validación de columnas, eliminación de textos vacíos (19), normalización de etiquetas (0 no reconocidas), eliminación de textos idénticos con etiquetas contradictorias (533, todos con el marcador literal `empty`) y de duplicados exactos (577).
- **Dataset final:** 17 521 correos (10 978 legítimos, 62,66 %; 6 543 phishing, 37,34 %).
- **División:** estratificada 80/20 con `random_state=42`. Entrenamiento: 14 016 (8 782 / 5 234). Prueba: 3 505 (2 196 / 1 309).

# 7. Arquitectura implementada

```
┌──────────────────────────── Frontend (React + Vite) ────────────────────────────┐
│ pages/  Dashboard · Analizar · Historial · Estadísticas · Modelo IA · Config.   │
│ components/ (tarjetas, gráficas Recharts, tablas, modales)  hooks/  layouts/    │
│ services/api.js (Axios) ──────────────── HTTP/JSON ──────────────┐              │
└──────────────────────────────────────────────────────────────────┼──────────────┘
                                                                   ▼
┌──────────────────────────── Backend (FastAPI + Uvicorn) ────────────────────────┐
│ routers/   health · analyze · analyses · stats · model     (Swagger en /docs)  │
│ schemas/   Pydantic (validación de entrada y salida)                           │
│ services/  analysis_service · stats_service · email_parser · model_service     │
│ ml/        preprocessing · dataset · training · evaluation · model_store ·     │
│            predictor (modelo cargado una sola vez al iniciar)                   │
│ models/ + database.py   SQLAlchemy ORM ──► SQLite (phishiguard.db)              │
└────────────────────────────────────────────────────────────────────────────────┘
   scripts/ download_dataset · import_dataset · train_model · evaluate_model ·
            demo_predictions · limitations_check      →  data/  y  trained_models/
```

Decisiones de diseño:

- **Fábrica `create_app(settings)`**: permite crear instancias aisladas en las pruebas (BD y modelo temporales).
- **Configuración por variables de entorno** (`backend/.env`): `DATABASE_URL`, `MODEL_DIR`, `CORS_ORIGINS`, `STORE_EMAIL_BODY`, `LOG_LEVEL`. En el frontend: `VITE_API_URL`.
- **Carga del modelo en el arranque** (evento *lifespan*). Si falta o no supera la verificación de integridad, la API sigue funcionando, `/api/health` lo indica y `/api/analyze` responde 503.
- **Integridad del modelo**: el script de entrenamiento guarda el SHA-256 del `.joblib` en `model_metadata.json`; el backend solo carga el archivo del directorio configurado y solo si el hash coincide.

Endpoints implementados: `GET /api/health`, `POST /api/analyze`, `GET /api/analyses` (paginación, búsqueda,
filtros por resultado y riesgo), `GET /api/analyses/{id}`, `DELETE /api/analyses/{id}`,
`GET /api/stats` (parámetros `days` y `tz_offset`), `GET /api/model/info`, `GET /api/model/metrics`
y, adicionalmente, `GET /api/model/confusion-matrix.png`, `GET /api/mailbox/status` y `POST /api/mailbox/sync`.

La integración con Gmail se verificó con una Gmail API simulada y comprobando en el navegador la redirección a
Google. La vinculación con una cuenta real requiere configurar una vez un cliente OAuth en Google Cloud
(`docs/vincular_gmail.md`) y no forma parte de las pruebas automatizadas.

Tabla `analyses`: `id`, `sender`, `subject`, `body` (nulo si el usuario elige no guardarlo), `body_stored`,
`body_length`, `result`, `phishing_probability`, `risk_level`, `model_name`, `explanation` (JSON) y `created_at` (UTC).

# 8. Desarrollo de módulos

| Módulo | Archivos | Funcionalidad |
|---|---|---|
| Preparación de datos | `app/ml/dataset.py`, `scripts/import_dataset.py`, `scripts/download_dataset.py` | Lectura del CSV, detección de columnas, limpieza, informe JSON con los eliminados. Admite otros CSV mediante argumentos. |
| Preprocesamiento | `app/ml/preprocessing.py` | `clean_text` (usado dentro del Pipeline) y `build_model_input` (asunto + cuerpo). |
| Entrenamiento | `app/ml/training.py`, `scripts/train_model.py` | Pipelines, validación cruzada estratificada de 5 particiones, selección, guardado con hash. |
| Evaluación | `app/ml/evaluation.py`, `scripts/evaluate_model.py` | Métricas, *classification report*, FP/FN, ROC AUC, `metrics.json` y `confusion_matrix.png`. |
| Inferencia | `app/ml/predictor.py`, `app/ml/model_store.py` | Carga verificada, probabilidad, nivel de riesgo y explicación por términos. |
| API | `app/main.py`, `app/routers/*`, `app/schemas/*` | Endpoints, validación, CORS configurable, manejadores de errores que no reflejan el contenido recibido. |
| Servicios | `app/services/*` | Análisis y guardado, historial con búsqueda/filtros/paginación, estadísticas por día según la zona horaria del cliente, parser de correos completos. |
| Persistencia | `app/database.py`, `app/models/analysis.py` | SQLAlchemy 2 sobre SQLite. |
| Gmail vinculado | `app/services/google_client.py`, `app/services/mailbox_service.py`, `app/routers/mailbox.py` | «Continuar con Google» (OAuth 2.0 con PKCE y `state` de un solo uso, permiso `gmail.modify`). Revisión de la bandeja con la Gmail API sin marcar como leído, omisión de correos ya analizados (`Message-ID`) y etiqueta `PhishiGuard/Sospechoso` para los clasificados como phishing. Endpoints `POST /api/mailbox/google/start`, `GET /api/mailbox/google/callback`, `GET /api/mailbox/status`, `POST /api/mailbox/sync` y `DELETE /api/mailbox/account` (revoca el permiso). Revisión automática opcional. Guía en [`vincular_gmail.md`](vincular_gmail.md). |
| Procedencia y señales de estafa | `app/services/provenance_service.py`, `frontend/src/components/ProvenancePanel.jsx` | Análisis forense que complementa al modelo. Revisa remitente, «Responder a» y «Return-Path»; resultados SPF/DKIM/DMARC de `Authentication-Results`; servidor de origen (primera IP pública de `Received`) y su ubicación aproximada (ipwho.is); antigüedad del dominio (RDAP); enlaces a dominios que imitan marcas (paypa1, g00gle…) y frases típicas de estafa. Da un veredicto: probable estafa, sospechoso, verificado o sin señales. Solo se envían a servicios externos la IP y el dominio (desactivable con `EXTERNAL_LOOKUPS=false`). En la cuenta real, todas las notificaciones de Yape/BCP salieron «verificado» (DMARC pass), mientras que el modelo las había marcado como phishing por el idioma. |
| Usuarios e inicio de sesión | `app/models/user.py`, `app/services/user_service.py`, `app/routers/auth.py`, `frontend/src/pages/LoginPage.jsx` | Registro con correo y contraseña (hash scrypt con sal), «Continuar con Google» (OpenID Connect con permisos `openid email profile`, sin verificación de la app) y administrador definido en `.env`. Cada usuario ve solo sus análisis, estadísticas, Gmail y envíos; la configuración de Google es exclusiva del administrador (403). Endpoints `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/google/start`, `GET /api/auth/providers` y `GET /api/auth/me`. |
| Configuración inicial | `app/services/setup_service.py`, `app/routers/setup.py`, `frontend/src/components/SetupWizard.jsx` | Asistente de 8 pasos que se abre la primera vez y guía la creación del cliente OAuth en Google Cloud. El ID y el secreto se pegan en la web; el backend los comprueba con Google (un código ficticio devuelve `invalid_client` o `invalid_grant`) y los guarda cifrados. Endpoints `GET /api/setup/status`, `POST` y `DELETE /api/setup/google`. |
| Redactar y enviar | `app/services/compose_service.py`, `app/routers/compose.py`, `frontend/src/pages/ComposePage.jsx` | Redacción de correos enviados con la Gmail API (`gmail.send`). Antes de enviar, el modelo revisa el mensaje (`POST /api/compose/check`); si lo clasifica como phishing, `POST /api/compose/send` responde 409 hasta que el usuario confirma (`acknowledge_risk`). Historial de envíos en `GET /api/compose/sent`. |
| Frontend | `frontend/src/*` | Seis páginas con menú lateral, modo claro/oscuro, diseño responsive, estados vacíos y de error, gráficas de Recharts, iconos de Lucide y cliente Axios. |

Medidas de seguridad y privacidad implementadas:

- El contenido de los correos se trata como datos no confiables: no se siguen enlaces, no se abren adjuntos y el HTML se convierte a texto. En la interfaz se muestra como texto plano; React escapa el contenido y no se usa `dangerouslySetInnerHTML`.
- Opción «Guardar el contenido completo en el historial» (por petición y valor predeterminado en Configuración y en `STORE_EMAIL_BODY`). Si se desactiva, solo se guarda la longitud del cuerpo.
- Los registros (*logs*) solo incluyen id, resultado y probabilidad. Los errores 422 no devuelven el valor recibido y los 500 devuelven un mensaje genérico.
- **Inicio de sesión obligatorio** (`POST /api/auth/login`). Hay un único administrador, cuyas credenciales por defecto son `admin`/`admin` y se configuran con `ADMIN_USERNAME`/`ADMIN_PASSWORD`. El login devuelve un token firmado con HMAC-SHA256 que caduca a las 8 h (`SESSION_HOURS`). Todas las rutas, salvo `/api/health` y el login, responden 401 sin un token válido. Tras 5 intentos fallidos, el cliente queda bloqueado 5 minutos (429). La interfaz avisa si siguen activas las credenciales por defecto.
- PhishiGuard nunca recibe la contraseña de Google: el usuario inicia sesión en la página de Google (OAuth 2.0). Solo se guarda el token de actualización, **cifrado con Fernet** (`cryptography`) usando `SECRET_KEY` o `backend/.secret_key`; nunca se devuelve al navegador y se revoca al desvincular. Mientras la app no esté verificada por Google, funciona en modo de prueba: hasta 100 usuarios agregados manualmente, aviso «app no verificada» y permiso que caduca a los 7 días.
- Verificación SHA-256 del modelo antes de deserializarlo.
- CORS restringido a los orígenes configurados y a los métodos GET, POST y DELETE.

# 9. Pruebas realizadas

Todas se ejecutaron el 28/10/2026 en Windows 11 con Python 3.14.4 y Node.js 24.18.0. Las salidas completas
están en `evidence/`.

| Prueba | Herramienta / comando | Resultado |
|---|---|---|
| Pruebas automatizadas del backend | `python -m pytest -v` (en `backend/`) | **141 pasadas, 0 fallidas** (`pytest_resultados.txt`) |
| Conexión frontend-backend (login, 401 sin sesión, Axios, CORS, análisis/consulta/eliminación) | `npm run check:api -- --analyze` | **9/9 comprobaciones correctas** (`check_api_resultados.txt`) |
| Prueba funcional de la interfaz en navegador real (Edge headless, Playwright): login, registro, «Continuar con Google», vinculación de Gmail, análisis, historial, redactar, etc. | `npm run test:e2e` | **23/23 pasos correctos** (`e2e_resultados.txt`, `screenshots/`) |
| Compilación de producción del frontend | `npm run build` | Correcta |
| Ejemplos manuales de demostración con el modelo real | `python -m scripts.demo_predictions` | Ver §10.3 |

Cobertura de las pruebas de pytest:

| Archivo | Nº | Qué verifica |
|---|---:|---|
| `test_health_and_errors.py` | 6 | Inicio del backend y `/api/health`; Swagger documenta los 8 endpoints; error 500 genérico sin filtrar detalles; 404; CORS acepta el origen del frontend y rechaza otros. |
| `test_model.py` | 11 | Modelo disponible e información; métricas; **rechazo de un modelo manipulado** (hash distinto) con 503; modelo ausente (503/404); umbrales de riesgo; carga y predicción con el **modelo real entrenado**. |
| `test_analyze.py` | 13 | Análisis con predicción real; validación de campos (vacío, corto, remitente inválido, longitudes máximas); el error no refleja la entrada; parseo de correo completo multiparte y HTML; correo sin cuerpo; opción de privacidad. |
| `test_history_and_stats.py` | 9 | Almacenamiento y listado; paginación; búsqueda; filtros; parámetros inválidos; detalle y eliminación; **persistencia tras reiniciar la aplicación**; estadísticas vacías y calculadas desde la BD. |
| `test_auth.py` | 17 | Login con `admin`/`admin`; credenciales incorrectas; las 10 rutas protegidas responden 401 sin token; `/api/health` es pública; tokens falsificados, caducados o firmados con otra clave se rechazan; bloqueo (429) tras 5 fallos; credenciales configurables. |
| `test_mailbox.py` | 14 | «Continuar con Google» con una **Gmail API simulada**: sin credenciales OAuth (400); URL de consentimiento (scope, PKCE S256, `redirect_uri`); el retorno guarda el token cifrado; se rechazan `state` falsificados o reutilizados; cancelación o permiso de Gmail no concedido; la revisión solo añade etiquetas (nunca quita, borra ni envía) y solo a los clasificados como phishing; no reanaliza correos; permiso caducado → «volver a conectar»; desvincular revoca el token; requiere sesión; migración de bases de datos antiguas. |
| `test_users.py` | 14 | Hash de contraseñas; registro e inicio de sesión con correo; validaciones (contraseña corta, correo no válido, nombre vacío, correo duplicado); **aislamiento entre usuarios** (no ven, no consultan ni borran análisis ajenos; estadísticas propias); solo el administrador cambia la configuración de Google (403); disponibilidad de Google; «Continuar con Google» crea la cuenta, no la duplica y la enlaza con un registro existente con el mismo correo; errores que vuelven al login; cada usuario vincula su propio Gmail. |
| `test_setup_compose.py` | 17 | Configuración inicial: estado la primera vez; credenciales comprobadas, guardadas cifradas y usadas sin reiniciar; secreto incorrecto rechazado sin guardar; validación de formato; borrado; requiere sesión. Envío: revisión sin guardar en el historial; envío de un mensaje legítimo (MIME con From/To/Cc/Subject correctos); un mensaje con apariencia de phishing devuelve 409 y no se envía sin confirmación; validación de destinatarios; inyección de cabeceras en el asunto rechazada; requiere Gmail vinculado y permiso de envío. |
| `test_ml_pipeline.py` | 14 | Limpieza de texto; normalización de etiquetas; preparación del dataset (vacíos, contradictorios, duplicados, etiquetas desconocidas); validación de columnas; métricas y FP/FN; criterio de selección. |

Las pruebas de la API usan una BD temporal y un modelo pequeño entrenado con 20 frases sintéticas; no se usan para
reportar rendimiento. La prueba E2E crea análisis reales y recorre: redirección al login sin sesión → login
erróneo → login `admin`/`admin` → configuración inicial de 8 pasos (con credenciales ficticias que **Google rechazó de
verdad**: «Google no reconoce ese ID de cliente…») → retorno de Google con error → retorno «vinculado» falso rechazado
→ estado vacío del dashboard → validación del formulario → análisis de los dos ejemplos → correo completo sin
guardar el cuerpo → historial (búsqueda, filtro y detalle) → eliminación → estadísticas → dashboard → modelo →
configuración (aviso de credenciales y apertura del asistente) → redactar correo sin Gmail vinculado → modo oscuro →
vista móvil → cierre de sesión. En una ejecución anterior con credenciales configuradas se comprobó también la
redirección de «Continuar con Google» a accounts.google.com.

El formulario de «Redactar correo» con una cuenta vinculada se revisó aparte en el navegador
(`screenshots/11c_redactar_revision_phishing.png`), con una cuenta ficticia insertada en una base de datos temporal y
sin enviar nada. «Enviar» está deshabilitado antes de la revisión. Con un mensaje que el modelo estimó como phishing
(97,9 %), «Enviar de todos modos» solo se habilita tras marcar la confirmación.

# 10. Resultados preliminares

## 10.1 Comparación de algoritmos (`evidence/training_report.json`)

Validación cruzada estratificada de 5 particiones sobre el conjunto de entrenamiento (media ± desviación estándar,
clase positiva = phishing):

| Modelo | Accuracy CV | Precision CV | Recall CV | F1 CV |
|---|---|---|---|---|
| Multinomial Naive Bayes | 0,9750 ± 0,0029 | 0,9853 ± 0,0020 | 0,9471 ± 0,0065 | 0,9658 ± 0,0041 |
| **Regresión Logística** | **0,9837 ± 0,0016** | 0,9810 ± 0,0038 | **0,9752 ± 0,0037** | **0,9781 ± 0,0022** |

Ambos modelos evaluados en el conjunto de prueba (solo informativo; no se usa para elegir):

| Modelo | Accuracy | Precision | Recall | F1 | ROC AUC | FP | FN |
|---|---|---|---|---|---|---:|---:|
| Multinomial Naive Bayes | 0,9740 | 0,9849 | 0,9450 | 0,9645 | 0,9975 | 19 | 72 |
| **Regresión Logística** | **0,9823** | 0,9837 | **0,9687** | **0,9761** | 0,9974 | 21 | **41** |

**Criterio de selección:** mayor F1 de phishing en validación cruzada. Si la diferencia fuera menor de 0,005, se
elegiría el de mayor precisión (menos falsos positivos). La diferencia observada (0,0123) supera esa tolerancia, así
que se seleccionó la **Regresión Logística**. A cambio de 2 falsos positivos más en la prueba (21 frente a 19),
detecta 31 correos phishing más (41 falsos negativos frente a 72).

## 10.2 Modelo seleccionado en el conjunto de prueba (`evidence/metrics.json`)

3 505 correos no usados en el entrenamiento; umbral de decisión 0,5.

| Métrica | Valor |
|---|---|
| Accuracy | 0,9823 |
| Precision (phishing) | 0,9837 |
| Recall (phishing) | 0,9687 |
| F1-score (phishing) | 0,9761 |
| ROC AUC | 0,9974 |
| Falsos positivos | 21 (tasa 0,96 % de los legítimos) |
| Falsos negativos | 41 (tasa 3,13 % de los phishing) |

| | Predicho legítimo | Predicho phishing |
|---|---:|---:|
| **Real legítimo** | 2 175 | 21 |
| **Real phishing** | 41 | 1 268 |

![Matriz de confusión](../evidence/confusion_matrix.png)

*Classification report:* legítimo, precision 0,9815, recall 0,9904, F1 0,9859 (soporte 2 196); phishing, precision 0,9837,
recall 0,9687, F1 0,9761 (soporte 1 309); macro F1 0,9810.

## 10.3 Ejemplos manuales de demostración (`evidence/demo_predictions.json`)

Correos sintéticos redactados para la demostración (no forman parte del dataset):

| Ejemplo | Esperado | Predicción del modelo | P(phishing) | Riesgo |
|---|---|---|---:|---|
| «Urgent: Your account has been suspended» (remitente `paypa1-support.com`) | phishing | phishing | 0,9444 | alto |
| «Project meeting moved to Thursday» | legítimo | legítimo | 0,0100 | bajo |

En el ejemplo sospechoso, los términos que más empujaron hacia phishing fueron `click`, `account`, `suspended`,
`verify`, `numtoken hours` y `hours`. El término que más empujó hacia legítimo fue `urltoken`. Esto ilustra que los
pesos reflejan correlaciones del dataset y no reglas de seguridad: en estos datos, la presencia de una URL no
está asociada a phishing.

## 10.4 Interpretación

Las métricas son altas, pero corresponden a este dataset concreto y a su definición de la clase positiva (§11). No
deben extrapolarse a correos reales de otros orígenes ni a otros idiomas sin una evaluación adicional.

# 11. Dificultades y limitaciones

**Dificultades encontradas durante el desarrollo**

- El dataset contenía 533 filas con el marcador `empty` etiquetadas en ambas clases, 577 duplicados exactos y un texto de más de 17 millones de caracteres. Se resolvió con la preparación documentada y el truncado a 20 000 caracteres.
- Se usaron versiones muy recientes del entorno (Python 3.14, React 19, Vite 8, Tailwind 4, lucide-react 1.x). Por eso hubo que adaptar la sintaxis de Tailwind 4 (`@utility`) y sustituir `httpx` por `httpx2` para eliminar un aviso de obsolescencia de Starlette.
- Las gráficas de Recharts se animan al montarse, así que la prueba E2E espera a que termine la animación antes de capturar.

**Limitaciones del prototipo**

1. **Semántica de la etiqueta.** En una muestra aleatoria de 10 correos de la clase «Phishing Email», 8 eran publicidad no solicitada, 1 texto aleatorio de spam y 1 fraude de pago por adelantado (`evidence/limitaciones.json`). El modelo aprende «correo malicioso o no deseado», no exclusivamente robo de credenciales.
2. **Idioma.** El dataset está en inglés. Con dos correos sintéticos en español, el sospechoso obtuvo P(phishing) = 0,7987, pero el legítimo se clasificó **erróneamente como phishing** (0,5814, riesgo medio; solo 11 términos reconocidos). Al vincular un Gmail real se repitió el problema: notificaciones de Yape/BCP y un aviso de almacenamiento de Google se clasificaron como phishing (entre 93 % y 95 %), y los términos de mayor peso fueron palabras vacías del español («por», «se», «este», «para», «correo»). **Mitigación implementada:** un detector de idioma (`app/ml/language.py`) marca como «poco fiable» todo resultado de un correo que no esté en inglés. Esos correos no se etiquetan en Gmail ni exigen confirmación al enviarlos, y los análisis antiguos se reclasifican al iniciar el backend. En la cuenta real, 19 de los 25 correos analizados quedaron como poco fiables. La solución de fondo es reentrenar con datos en español (§12).
3. **Solo texto.** No se analizan cabeceras técnicas (SPF, DKIM, DMARC, rutas `Received`), la reputación de dominios ni el destino de las URL, que se reducen al token `urltoken`. El remitente se guarda y se muestra, pero no se usa en la predicción porque el dataset no lo incluye.
4. **Probabilidades no calibradas.** No se ha verificado la calibración de `predict_proba`, por lo que los umbrales de riesgo (30 % / 70 %) son una convención del prototipo.
5. **Explicaciones.** Las contribuciones por término describen el modelo lineal, no causas. Pueden ser contraintuitivas (por ejemplo, `urltoken` hacia legítimo).
6. **Antigüedad y representatividad.** El dataset no indica fechas, y el phishing actual (por ejemplo, el generado con IA) puede diferir de estos ejemplos.
7. **Prototipo local.** Hay usuarios (administrador, registrados y de Google) con datos separados, pero no hay recuperación de contraseña, verificación del correo en el registro ni panel de gestión de usuarios. El token se guarda en `localStorage` y no se puede revocar antes de que caduque. No hay HTTPS ni despliegue, y el bloqueo por intentos fallidos se mantiene en memoria, así que se reinicia con el backend. SQLite es adecuado para un solo usuario.
8. **Seguridad del modelo.** La verificación SHA-256 detecta modificaciones del archivo, pero el hash se guarda junto al modelo; no sustituye una firma criptográfica ni protege frente a quien controle esa carpeta.

# 12. Actividades pendientes

1. Incorporar datasets adicionales (en español y de phishing de credenciales) y evaluar el modelo por separado en cada uno.
2. Calibrar las probabilidades (`CalibratedClassifierCV`) y ajustar el umbral con una curva precisión-recall según el coste de los falsos positivos y negativos.
3. Analizar los 62 errores del conjunto de prueba (21 FP y 41 FN).
4. Añadir características no textuales: cabeceras de autenticación, dominio del remitente frente a dominios de las URL y número de enlaces.
5. Ajustar hiperparámetros con búsqueda en rejilla dentro de la validación cruzada.
6. Ampliar las funciones de la interfaz: exportar el historial y eliminar registros en bloque.
7. Desplegar con autenticación, HTTPS y una base de datos multiusuario.
8. Integrar las pruebas en un flujo de integración continua.

# 13. Referencias bibliográficas

- Anti-Phishing Working Group (APWG). *Phishing Activity Trends Reports*. <https://apwg.org/trendsreports/>
- Cyber Cop (subhajournal). *Phishing Email Detection* [dataset]. Kaggle. <https://www.kaggle.com/datasets/subhajournal/phishingemails> (copia en Hugging Face: <https://huggingface.co/datasets/zefang-liu/phishing-email-dataset>).
- Hosmer, D. W., Lemeshow, S. y Sturdivant, R. X. (2013). *Applied Logistic Regression* (3.ª ed.). Wiley.
- Jurafsky, D. y Martin, J. H. *Speech and Language Processing* (3.ª ed., borrador). Capítulos 4 («Naive Bayes, Text Classification, and Sentiment») y 5 («Logistic Regression»). <https://web.stanford.edu/~jurafsky/slp3/>
- Manning, C. D., Raghavan, P. y Schütze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press.
- McCallum, A. y Nigam, K. (1998). A comparison of event models for Naive Bayes text classification. *AAAI-98 Workshop on Learning for Text Categorization*.
- Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- Python Software Foundation. *pickle — Python object serialization* (advertencia de seguridad). <https://docs.python.org/3/library/pickle.html>
- Sokolova, M. y Lapalme, G. (2009). A systematic analysis of performance measures for classification tasks. *Information Processing & Management*, 45(4), 427–437.
- Documentación oficial de FastAPI (<https://fastapi.tiangolo.com>), SQLAlchemy (<https://docs.sqlalchemy.org>), React (<https://react.dev>), Vite (<https://vite.dev>), Tailwind CSS (<https://tailwindcss.com>) y Recharts (<https://recharts.org>).
