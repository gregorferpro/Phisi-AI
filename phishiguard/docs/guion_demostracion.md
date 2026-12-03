# Guion de demostración (≈ 7 minutos)

Secuencia: **Datos → Procesamiento → Técnica de IA → Implementación → Funcionamiento → Resultados preliminares**.

## Preparación (antes de presentar)

1. Terminal 1, en `backend/`: `.\.venv\Scripts\Activate.ps1` y después `uvicorn app.main:app --reload`.
2. Terminal 2, en `frontend/`: `npm run dev`.
3. En el navegador, abra `http://localhost:5173` (en otra pestaña, `http://localhost:8000/docs`).
4. Opcional: tenga abiertos `docs/dataset.md` y `evidence/confusion_matrix.png`.
5. Opcional: para empezar con el historial vacío, detenga el backend y borre `backend/phishiguard.db` (se recrea al iniciar).

---

## 1. Datos — 1:00

**Mostrar:** `docs/dataset.md` o la tarjeta «Dataset y preparación» de la página *Modelo de IA*.

**Decir:**
- «Usamos un dataset público real: *Phishing Email Detection*, publicado en Kaggle y descargado de su copia en Hugging Face, con licencia LGPL 3.0. Está en inglés.»
- «Tiene 18 650 correos: 11 322 seguros y 7 328 de phishing.»
- «Al revisarlo encontramos que la clase phishing incluye mucho spam y fraude, no solo robo de credenciales. Lo documentamos como limitación.»

## 2. Procesamiento — 1:00

**Mostrar:** la salida de `python -m scripts.import_dataset` (`evidence/dataset_report.json`) y `app/ml/preprocessing.py`.

**Decir:**
- «El script valida las columnas, elimina 19 textos vacíos, 533 filas contradictorias (todas con el marcador `empty`) y 577 duplicados. Quedan 17 521 correos: 62,7 % legítimos y 37,3 % phishing.»
- «La limpieza pasa el texto a minúsculas, quita el HTML y reemplaza URLs, correos y números por tokens. Esa función forma parte del Pipeline, así que se aplica igual al entrenar y al predecir.»

## 3. Técnica de IA — 1:15

**Mostrar:** la página *Modelo de IA* (Configuración → Ver detalles del modelo), tabla «Comparación de algoritmos».

**Decir:**
- «Es aprendizaje supervisado: TF-IDF con unigramas y bigramas convierte cada correo en un vector y un clasificador estima la probabilidad de phishing.»
- «Comparamos Multinomial Naive Bayes, el modelo inicial, con la Regresión Logística. Usamos un Pipeline de scikit-learn y validación cruzada de 5 particiones solo sobre el 80 % de entrenamiento, con `random_state=42`. Así evitamos la fuga de información.»
- «Elegimos por F1 de phishing. La Regresión Logística obtuvo 0,978 frente a 0,966 de Naive Bayes. Tiene casi los mismos falsos positivos, 21 frente a 19 en prueba, y muchos menos falsos negativos, 41 frente a 72.»

## 4. Implementación — 1:00

**Mostrar:** Swagger (`/docs`) y el diagrama de arquitectura del informe (§7).

**Decir:**
- «El backend usa FastAPI con esquemas Pydantic, SQLAlchemy y SQLite. El modelo se carga una sola vez al iniciar y solo si su hash SHA-256 coincide con el registrado al entrenarlo.»
- «El frontend usa React con Vite, Tailwind, Recharts y Axios. Todos los datos que muestra vienen de la API.»
- «El acceso está protegido con inicio de sesión, y Gmail se vincula con "Continuar con Google": PhishiGuard nunca ve la contraseña y el permiso se guarda cifrado.»
- «La primera vez, un asistente guía la configuración con Google; después se pueden redactar correos, y la IA los revisa antes de enviarlos.»
- «Hay 101 pruebas de pytest, una comprobación de conexión de 9 puntos y una prueba en navegador de 21 pasos. Todas pasaron.»

## 5. Funcionamiento — 2:00

**Mostrar** en `http://localhost:5173`:

0. **Login:** muestre las opciones «Continuar con Google» y «Crear cuenta», y entre con Google o con `admin` / `admin`. Si aparece «Vincular su cuenta de Gmail», pulse **Continuar con Google** y vincule su cuenta (debe estar en la lista de usuarios de prueba de Google Cloud), o pulse «Ahora no».
1. **Dashboard**: estado vacío o métricas actuales.
2. **Analizar correo** → «Ejemplo sospechoso» → **Analizar con IA**.
   - «El modelo lo clasifica como PHISHING con una probabilidad estimada del 94,4 % y riesgo alto.» *(Lea el valor que aparezca en pantalla: es la predicción real.)*
   - Señale los términos (`click`, `account`, `suspended`, `verify`) y el aviso: «son indicios estadísticos, no una explicación causal».
3. «Ejemplo legítimo» → **Analizar con IA**: «LEGÍTIMO, alrededor del 1 %, riesgo bajo».
4. Pestaña **Correo completo**, ejemplo sospechoso, desmarcar «Guardar el contenido completo» y analizar: «el backend extrae remitente y asunto de las cabeceras, y el cuerpo no se guarda».
5. **Historial**: buscar «Thursday», filtrar por phishing, abrir un detalle y eliminar un registro.
6. **Estadísticas**: evolución por día, distribución y niveles de riesgo.
7. Si Gmail está vinculado: **Redactar correo**. Escriba un mensaje sospechoso y pulse «Revisar con IA» para mostrar el aviso y la confirmación; después, envíe uno normal.
8. Cambiar a **modo oscuro** desde la barra superior.

## 6. Resultados preliminares — 0:45

**Mostrar:** la página *Modelo de IA* (métricas y matriz de confusión).

**Decir:**
- «Sobre 3 505 correos de prueba no usados en el entrenamiento: accuracy 98,2 %, precision 98,4 %, recall 96,9 % y F1 97,6 %. Hubo 21 falsos positivos y 41 falsos negativos.»
- «Limitaciones: estos resultados valen para este dataset en inglés. Un correo legítimo en español se clasificó como phishing, y la etiqueta incluye spam. Los siguientes pasos son agregar datos en español, calibrar las probabilidades y analizar las cabeceras.»

---

**Plan B si algo falla:** las capturas de `evidence/screenshots/` muestran cada paso de la demostración
ejecutado con el modelo real.
