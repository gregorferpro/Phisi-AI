# Vincular Gmail con «Continuar con Google»

PhishiGuard se conecta a Gmail con **OAuth 2.0**, el mismo sistema que usan las aplicaciones que muestran el botón
«Continuar con Google». El usuario nunca escribe su contraseña en PhishiGuard: inicia sesión en la página de Google
y concede el permiso.

## Para el usuario (un clic)

1. Pulse **Vincular Gmail**. Lo encontrará en la ventana que aparece al iniciar sesión, en el Dashboard, en **Configuración** y en **Redactar correo**. El botón lleva directamente a Google.
2. En la página de Google, elija su cuenta y confirme que es usted como lo pida Google según su cuenta: **huella, Face ID, llave de acceso o un código**. PhishiGuard no puede pedir esa verificación por sí mismo; Google solo da acceso a Gmail cuando la persona confirma en su propia página.
3. Si aparece *«Google no verificó esta app»*, pulse **Continuar** o **Configuración avanzada → Ir a PhishiGuard**. Marque los permisos de Gmail y pulse **Continuar**.
4. Volverá a PhishiGuard con el mensaje **«¡Gmail vinculado!»**.

Los correos que el modelo clasifique como phishing reciben en Gmail la etiqueta **PhishiGuard/Sospechoso** y
aparecen en el Historial con la insignia «Gmail». PhishiGuard **no borra, no archiva ni marca como leído** ningún
correo, y solo **envía** los que el usuario redacte y confirme en **Redactar correo** (ver más abajo).

---

## Para el administrador: configuración única en Google Cloud (≈ 10-15 minutos)

Este paso se hace **una sola vez**, con cualquier cuenta de Google, y es gratuito.

**La forma más fácil es seguir el asistente de PhishiGuard.** La primera vez que inicie sesión, mientras Google no
esté configurado, se abre **«Configuración inicial de PhishiGuard»**. Se puede volver a abrir desde
**Configuración → Configuración inicial**. El asistente:

- tiene un botón por paso que abre la página exacta de Google Cloud;
- incluye botones **Copiar** para los valores que hay que pegar (nombre de la app y URI de redireccionamiento);
- al final pide pegar el **ID** y el **Secreto del cliente**. Los **comprueba con Google** antes de guardarlos (cifrados) y no hace falta editar archivos ni reiniciar el backend.

Si se pospone («Configurar más tarde»), vuelve a aparecer la próxima vez que se abra el navegador. Los pasos que
sigue el asistente son los siguientes; también puede hacerlos a mano.

### 1. Crear el proyecto

1. Entre en <https://console.cloud.google.com/>.
2. En el selector de proyectos (arriba a la izquierda), pulse **Proyecto nuevo**, escriba `PhishiGuard` y pulse **Crear**. Asegúrese de que quede seleccionado.

### 2. Habilitar la Gmail API

1. Abra <https://console.cloud.google.com/apis/library/gmail.googleapis.com>.
2. Pulse **Habilitar**.

### 3. Configurar la pantalla de consentimiento

1. Abra <https://console.cloud.google.com/auth/overview> («Google Auth Platform») y pulse **Comenzar**.
2. **Información de la app:** nombre `PhishiGuard` y su correo como correo de asistencia.
3. **Público:** elija **Externo**.
4. **Información de contacto:** su correo. Acepte la política y pulse **Crear**.

### 4. Publicar la app (recomendado) o agregar usuarios de prueba

Vaya a **Público** (<https://console.cloud.google.com/auth/audience>) y elija una opción:

- **Recomendado: pulse «Publicar app» → Confirmar.** Cualquier persona con cuenta de Google podrá vincular su Gmail sin que usted la agregue, y el permiso **no caduca cada 7 días**. Como la app no está verificada por Google, cada persona verá la advertencia «Google no verificó esta app» (Configuración avanzada → Ir a PhishiGuard), con un límite de **100 personas en total** durante la vida del proyecto.
- **Dejarla en prueba:** en **Usuarios de prueba**, pulse **Add users** y escriba cada Gmail (hasta 100). Solo esas personas podrán vincularse y el permiso caduca a los 7 días.

> Si al pulsar «Vincular Gmail» Google muestra «Acceso bloqueado… error 403: access_denied», la app está en prueba y ese Gmail no está en la lista.

### 5. Crear las credenciales (ID de cliente)

1. Vaya a **Clientes** (<https://console.cloud.google.com/auth/clients>) y pulse **Crear cliente**.
2. **Tipo de aplicación:** *Aplicación web*. **Nombre:** `PhishiGuard local`.
3. En **URI de redireccionamiento autorizados**, pulse **Agregar URI** y escriba exactamente:

   ```
   http://localhost:8000/api/mailbox/google/callback
   ```

4. Pulse **Crear**. Copie el **ID de cliente** y el **Secreto del cliente**.

### 6. Pegar las credenciales en PhishiGuard

**Opción recomendada:** péguelas en el último paso del asistente (**Comprobar y guardar**).

**Alternativa con archivo:** en la carpeta `phishiguard/backend`, cree o edite el archivo `.env` (puede partir de
`.env.example`). Las credenciales guardadas desde el asistente tienen prioridad sobre las de `.env`.

```env
GOOGLE_CLIENT_ID=123456789-abc.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-xxxxxxxxxxxxxxxx
```

Reinicie el backend (`Ctrl + C` y `uvicorn app.main:app --reload`). El botón **Continuar con Google** ya estará
activo para todos los usuarios.

---

## Redactar y enviar correos

En el menú **Redactar correo** puede escribir un correo (Para, CC, Asunto, Mensaje) y enviarlo con su Gmail vinculado:

1. Pulse **Revisar con IA**. El mismo modelo que analiza los correos recibidos estima la probabilidad de phishing y muestra los términos que más influyeron.
2. Si **no parece phishing**, pulse **Enviar**.
3. Si **parece phishing**, PhishiGuard le avisa y solo permite enviarlo si marca *«Entiendo que el modelo considera este mensaje como posible phishing…»* y pulsa **Enviar de todos modos**. El backend también exige esta confirmación, así que no se puede saltar desde la API.
4. Si cambia el mensaje después de revisarlo, hay que revisarlo de nuevo antes de enviarlo.

Los últimos envíos aparecen en la misma página: fecha, destinatarios, asunto, probabilidad y si se envió pese al
aviso. Para enviar hace falta el permiso **«Enviar correo electrónico en tu nombre»** en la ventana de Google; si se
desmarcó, PhishiGuard pedirá volver a conectar.

## Limitaciones de Google (importante)

Google clasifica el acceso a Gmail como **permiso restringido**. Para quitar la advertencia y el límite de
usuarios, Google exige una verificación y una auditoría de seguridad externa, pensadas para empresas. Sin ella:

| | En prueba | Publicada sin verificar |
|---|---|---|
| Quién puede vincularse | Solo los usuarios de prueba agregados | Cualquier cuenta de Google |
| Límite | 100 usuarios de prueba | 100 personas en total |
| Advertencia de Google | «Google no verificó esta app» → Continuar | «Google no verificó esta app» → Configuración avanzada → Ir a PhishiGuard |
| El permiso caduca | A los 7 días («Volver a conectar») | No caduca |

Para un prototipo académico o una demostración, ambas opciones son suficientes.

## Opciones (en `backend/.env`)

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | — | Credenciales creadas en el paso 5 |
| `GOOGLE_REDIRECT_URI` | `http://localhost:8000/api/mailbox/google/callback` | Debe coincidir con la URI registrada en Google |
| `FRONTEND_URL` | `http://localhost:5173` | Adónde vuelve el usuario después de Google |
| `MAILBOX_LABEL` | `PhishiGuard/Sospechoso` | Etiqueta para los correos clasificados como phishing |
| `MAILBOX_APPLY_LABEL` | `true` | `false` para solo registrar en el historial, sin etiquetar |
| `MAILBOX_LOOKBACK_DAYS` | `7` | Días hacia atrás que se revisan |
| `MAILBOX_MAX_MESSAGES` | `25` | Máximo de correos por revisión (los más recientes) |
| `MAILBOX_SYNC_INTERVAL_MINUTES` | `5` | Revisión automática cada *N* minutos mientras el backend esté encendido (`0` = solo manual). La interfaz se actualiza sola cada 30 s. |
| `EXTERNAL_LOOKUPS` | `true` | Consultar la ubicación de la IP de origen (ipwho.is) y la antigüedad del dominio (RDAP) en el análisis de procedencia |
| `STORE_EMAIL_BODY` | `true` | Si es `false`, de los correos importados solo se guarda remitente, asunto, resultado y longitud |

## Seguridad

- **Permisos solicitados:** `gmail.modify` (leer correos y añadir etiquetas; es el permiso mínimo de Google que permite etiquetar) y `gmail.send` (enviar los correos que el usuario redacta y confirma). PhishiGuard nunca quita etiquetas, borra ni archiva correos.
- **Credenciales de Google guardadas desde el asistente:** el secreto del cliente se guarda cifrado (Fernet) y nunca se devuelve al navegador; el ID se muestra enmascarado.
- **Envío:** los destinatarios se validan, el asunto no admite saltos de línea (evita inyectar cabeceras) y los registros no incluyen destinatarios ni contenido.
- **Inicio de sesión en Google:** se hace en la página de Google. El retorno se protege con un parámetro `state` de un solo uso (caduca a los 10 minutos) y con PKCE.
- **Token guardado:** solo el token de actualización, **cifrado** (Fernet) con `SECRET_KEY` o con la clave generada en `backend/.secret_key`. Nunca se envía al navegador ni aparece en los registros.
- **Desvincular:** **Configuración → Desvincular** borra el token y lo revoca en Google. El usuario también puede retirar el acceso en <https://myaccount.google.com/permissions>.
- `backend/.env` y `backend/.secret_key` están en `.gitignore`: no los comparta ni los suba a un repositorio.

## Limitaciones del análisis

- El modelo se entrenó con correos **en inglés** y tiende a marcar como phishing correos normales en español. Con cuentas reales se vio en notificaciones de Yape/BCP y en un aviso de almacenamiento de Google: los términos que más pesaron fueron palabras comunes como «por», «se», «este» o «correo». Por eso PhishiGuard detecta el idioma, y **si el correo no está en inglés marca el resultado como «poco fiable» y no le pone la etiqueta en Gmail**. Al redactar un correo en otro idioma muestra el aviso, pero no exige la confirmación de riesgo.
- Solo se analiza el texto (asunto y cuerpo), sin SPF, DKIM, DMARC ni reputación de enlaces.
- La revisión automática solo funciona mientras el backend está en ejecución.
- La integración se probó con una Gmail API simulada (`backend/tests/test_mailbox.py` y `test_setup_compose.py`), comprobando en el navegador la redirección a Google y verificando que Google rechaza de verdad unas credenciales ficticias. La vinculación y el envío con una cuenta real requieren completar la configuración anterior.
