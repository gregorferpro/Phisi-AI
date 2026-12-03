# PhishGuard AI

**Sistema Inteligente para la Detección de Phishing, Spam y Mensajes Fraudulentos mediante Procesamiento de Lenguaje Natural y Machine Learning.**

El usuario pega un mensaje (correo, SMS, WhatsApp...) y el sistema lo clasifica en:

| Clase | Significado |
|-------|-------------|
| 0 | Legítimo |
| 1 | Spam |
| 2 | Phishing |

Además muestra la probabilidad de cada clase y una lista de **indicadores de riesgo** que explican el resultado.

---

## 1. Requisitos

- Windows 10/11
- Python 3.10 o superior (probado con Python 3.14)
- Visual Studio Code con la extensión **Python** (Microsoft)

No se usan APIs pagadas ni servicios externos: todo funciona localmente.

---

## 2. Ejecutar el proyecto desde VS Code

1. **Abrir la carpeta del proyecto**
   `Archivo > Abrir carpeta...` y seleccionar la carpeta `PhishGuard AI`.

2. **Abrir una terminal**
   `Terminal > Nueva terminal` (se abre PowerShell en la carpeta del proyecto).

3. **Crear el entorno virtual** (solo la primera vez)

   ```powershell
   python -m venv .venv
   ```

4. **Activar el entorno virtual**

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   Si PowerShell muestra un error de "ejecución de scripts deshabilitada", ejecutar una vez:

   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   ```

   y volver a activar. Al activarse, la terminal muestra `(.venv)` al inicio.

5. **Instalar las dependencias** (solo la primera vez)

   ```powershell
   pip install -r requirements.txt
   ```

6. **Seleccionar el intérprete en VS Code**
   `Ctrl + Shift + P` → `Python: Select Interpreter` → elegir el que dice `.venv`.
   (El archivo `.vscode/settings.json` ya lo sugiere por defecto.)

7. **(Opcional) Entrenar el modelo** y ver las métricas:

   ```powershell
   python -m ia.entrenamiento
   ```

   Si no se entrena manualmente, la aplicación lo entrena sola la primera vez que se inicia.

8. **Ejecutar la aplicación**

   ```powershell
   python main.py
   ```

   También se puede usar `F5` en VS Code y elegir **"PhishGuard AI (interfaz)"** (configurado en `.vscode/launch.json`).

> **Importante:** los comandos deben ejecutarse desde la carpeta raíz del proyecto (donde está `main.py`).

---

## 3. Estructura del proyecto

```
PhishGuard AI/
├── main.py                       # Punto de entrada: abre la interfaz
├── requirements.txt              # Dependencias
├── README.md
├── interfaz/
│   └── ventana_principal.py      # CAPA DE PRESENTACIÓN (PyQt6)
├── servicios/
│   └── analizador.py             # CAPA DE LÓGICA: validación, reglas, respuesta, guardado
├── ia/
│   ├── preprocesamiento.py       # Limpieza de texto y detección de URLs
│   ├── entrenamiento.py          # Entrena y compara LR vs Naive Bayes
│   └── predictor.py              # Carga el modelo y predice
├── datos/
│   └── database.py               # CAPA DE DATOS (SQLite)
├── dataset/
│   └── mensajes.csv              # Dataset etiquetado (texto,clase)
├── modelo/
│   ├── modelo_phishing.joblib    # Modelo entrenado
│   ├── vectorizador_tfidf.joblib # Vectorizador TF-IDF entrenado
│   └── reporte_entrenamiento.txt # Métricas del último entrenamiento
└── database/
    └── phishguard.db             # Historial de análisis (se crea automáticamente)
```

---

## 4. Arquitectura en capas

```
┌─────────────────────────────┐
│  Presentación (PyQt6)       │  interfaz/ventana_principal.py
└──────────────┬──────────────┘
               │ mensaje / resultado
┌──────────────▼──────────────┐
│  Lógica / Servicios         │  servicios/analizador.py
│  validar → predecir →       │
│  explicar → guardar         │
└───────┬──────────────┬──────┘
        │              │
┌───────▼──────┐ ┌─────▼────────┐
│ IA (sklearn) │ │ Datos        │
│ ia/*.py      │ │ SQLite       │
└──────────────┘ └──────────────┘
```

Cada capa solo se comunica con la capa siguiente: la interfaz nunca accede directamente al modelo ni a la base de datos.

---

## 5. Pipeline de Inteligencia Artificial

```
Mensaje → Preprocesamiento → TF-IDF → Modelo ML → Probabilidades → Clasificación
```

**Preprocesamiento** (`ia/preprocesamiento.py`):
1. Convertir a minúsculas.
2. Quitar tildes (`contraseña` → `contrasena`).
3. Reemplazar correos, URLs y números por palabras clave (`tokencorreo`, `tokenurl`, `tokennumero`), para que el modelo aprenda que "hay un enlace" sin memorizar enlaces concretos.
4. Eliminar signos de puntuación y caracteres especiales.
5. Eliminar palabras vacías muy frecuentes (`el`, `la`, `de`, `que`...).

**TF-IDF**: convierte cada texto en un vector numérico. Una palabra pesa más si aparece mucho en un mensaje pero poco en el resto del dataset. Se usan palabras sueltas y pares de palabras (`ngram_range=(1, 2)`), por ejemplo "su cuenta" o "verificar datos".

**Modelos comparados** (`ia/entrenamiento.py`):
- **Logistic Regression** (modelo principal).
- **Multinomial Naive Bayes** (modelo alternativo).

**Evaluación**: división 80 % entrenamiento / 20 % prueba (estratificada), con Accuracy, Precision, Recall, F1-score y Matriz de confusión. Se pone énfasis en la clase **phishing**.

**Criterio de selección**: se guarda el modelo con mayor **F1-score en phishing** (si empatan, el de mayor F1 macro).

Resultados obtenidos con el dataset incluido (195 mensajes, 39 de prueba):

| Modelo | Accuracy | F1 macro | Precision phishing | Recall phishing | F1 phishing |
|--------|---------:|---------:|-------------------:|----------------:|------------:|
| **Logistic Regression** | **92.3 %** | **92.3 %** | **86.7 %** | 100 % | **92.9 %** |
| Naive Bayes | 87.2 % | 86.7 % | 81.3 % | 100 % | 89.7 % |

→ **Modelo seleccionado: Logistic Regression.** El detalle completo (incluidas las matrices de confusión) queda en `modelo/reporte_entrenamiento.txt` y se ve en la pestaña **Estadísticas**.

> El dataset es pequeño y fue creado para fines académicos, por lo que las métricas son orientativas. Para mejorar el modelo basta con agregar más filas a `dataset/mensajes.csv` y volver a ejecutar `python -m ia.entrenamiento`.

---

## 6. Indicadores de riesgo (sistema de reglas)

En `servicios/analizador.py` hay un pequeño sistema de reglas basado en expresiones regulares que busca:

- **Lenguaje de urgencia**: urgente, inmediatamente, ahora, último aviso, 24 horas...
- **Solicitud de credenciales**: contraseña, clave, PIN, usuario, tarjeta, código, CVV...
- **Amenaza de bloqueo**: suspendida, bloqueada, desactivada, inhabilitada...
- **Premios o recompensas**: ganaste, premio, ganador, recompensa, gratis, sorteo...
- **Verificación de cuenta**: "verifique sus datos", "confirme su identidad", "inicie sesión", "haga clic"...
- **Enlaces**: `http://`, `https://`, `www.`, acortadores como `bit.ly`.
- **Enlaces sospechosos**: sin HTTPS, dominios poco comunes (`.xyz`, `.info`...) o que imitan servicios (`login`, `verificacion`, `seguridad`...).

**Estas reglas NO deciden la clasificación**: la decisión la toma siempre el modelo de Machine Learning. Las reglas solo explican al usuario por qué un mensaje puede ser sospechoso.

---

## 7. Base de datos

SQLite, archivo `database/phishguard.db`, tabla `analisis`:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | INTEGER | Identificador autoincremental |
| mensaje | TEXT | Mensaje analizado |
| resultado | TEXT | Legítimo / Spam / Phishing |
| probabilidad | REAL | Confianza de la predicción (%) |
| indicadores | TEXT | Indicadores detectados |
| fecha | TEXT | Fecha y hora del análisis |

---

## 8. Uso de la interfaz

- **Analizar**: pegar el mensaje y presionar **ANALIZAR** (o `Ctrl + Enter`). **Limpiar** borra el mensaje y el resultado.
- **Historial**: lista de análisis anteriores. Doble clic en una fila para ver el mensaje completo y sus indicadores.
- **Estadísticas**: total de mensajes por clase, distribución porcentual y métricas del modelo.

---

## 9. Probar cada módulo por separado

Útil para la defensa del proyecto (ejecutar desde la carpeta raíz):

```powershell
python -m datos.database          # prueba la base de datos
python -m ia.preprocesamiento     # muestra textos antes y después de limpiarlos
python -m ia.entrenamiento        # entrena, compara y guarda el modelo
python -m ia.predictor            # clasifica mensajes de ejemplo
python -m servicios.analizador    # análisis completo con indicadores
```

Si la consola muestra caracteres extraños en lugar de tildes, ejecutar antes: `$env:PYTHONIOENCODING="utf-8"`.
