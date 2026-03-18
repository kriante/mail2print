# Mail2Print 🖨️

> **Daemon de impresión por correo electrónico para Windows**  
> Monitorea una bandeja de entrada (Gmail u IMAP genérico), descarga los PDFs adjuntos y los envía automáticamente a una impresora de red o local, confirmando el resultado al remitente por email.

---

## ¿Qué hace?

| Paso | Descripción |
|------|-------------|
| 1 | Monitorea una cuenta de correo cada N segundos (configurable) |
| 2 | Detecta correos no leídos dirigidos a un alias específico |
| 3 | Descarga los adjuntos PDF |
| 4 | Detecta el formato del documento (Carta / Oficio) automáticamente |
| 5 | Imprime usando SumatraPDF (incluido) o el spooler nativo de Windows |
| 6 | Envía un correo de confirmación/error al remitente |
| 7 | Se minimiza al reloj del sistema y corre silenciosamente en segundo plano |

---

## Requisitos del sistema

- **Windows 10 / 11** (64-bit)
- **Python 3.10+** (solo para correr desde fuente; no requerido en la versión `.exe`)
- Impresora instalada y accesible en Windows
- Cuenta de Gmail o servidor IMAP/SMTP compatible

---

## Instalación rápida (versión ejecutable)

1. Descomprime la carpeta `Mail2Print_Carpeta.zip` en cualquier directorio (ej: `C:\Mail2Print\`)
2. Ejecuta `Mail2Print.exe`
3. Completa la configuración en la ventana que aparece (ver sección siguiente)
4. Pulsa **Iniciar Daemon** — la ventana se minimiza al reloj del sistema

> Para que inicie automáticamente con Windows, crea un acceso directo de `Mail2Print.exe`  
> y colócalo en: `shell:startup` (presiona Win+R, escribe `shell:startup`, Enter)

---

## Configuración

| Campo | Descripción | Ejemplo |
|-------|-------------|---------|
| **Email (Usuario)** | Cuenta que recibirá los correos con PDFs | `impresion@gmail.com` |
| **Alias** | Dirección alternativa de destino (filtro de inbox) | `impresion+printer@gmail.com` |
| **Password / App Password** | Contraseña de aplicación de Google (recomendado) | `abcd efgh ijkl mnop` |
| **Servidor IMAP** | Servidor de correo entrante | `imap.gmail.com` |
| **Puerto IMAP** | Puerto IMAP seguro | `993` |
| **Servidor SMTP** | Servidor de correo saliente | `smtp.gmail.com` |
| **Puerto SMTP** | Puerto SMTP con STARTTLS | `587` |
| **Impresora** | Nombre de la impresora instalada en Windows | `RICOH MP 3554 PCL 6` |
| **Intervalo (seg)** | Cada cuántos segundos revisar el correo | `60` |

### Autenticación con Google (recomendado)

1. Habilita la verificación en 2 pasos en tu cuenta de Google
2. Ve a **Cuenta de Google → Seguridad → Contraseñas de aplicaciones**
3. Genera una contraseña para "Correo / Windows"
4. Ingresa esa contraseña de 16 caracteres en el campo **Password**

### Autenticación OAuth2 (para usuarios avanzados)

Si tienes acceso a Google Cloud Console, puedes usar el flujo OAuth2 completo:
1. Presiona el botón **Vincular con Google** 
2. Se abrirá el navegador para autorizar — sigue el flujo normal de Google
3. El token se guarda localmente y se renueva automáticamente

---

## Cómo enviar un documento a imprimir

1. Desde cualquier dispositivo o aplicación, envía un correo a tu dirección de alias
2. Adjunta el PDF que deseas imprimir
3. El daemon lo detectará en el próximo ciclo de revisión y lo imprimirá automáticamente
4. Recibirás un correo de confirmación con el estado del trabajo

---

## Ícono en el reloj del sistema

| Ícono | Estado |
|-------|--------|
| 🟢 (Activo) | Daemon corriendo y monitoreando |
| ⚪ (Inactivo) | Daemon detenido |

**Clic derecho** sobre el ícono → **Configuración** para volver a abrir la ventana  
**Clic derecho** → **Salir** para cerrar completamente la aplicación

---

## Soporte de formatos de papel

Mail2Print detecta automáticamente el tamaño del documento:
- **Carta (8.5 × 11 in)** → Imprime en papel Carta
- **Oficio/Folio (8.5 × 13 in)** → Imprime en papel Folio usando el driver correcto

---

## Licencia

MIT License — Ver archivo `LICENSE` para más detalles.  
Desarrollado con ❤️ por [Ruben Nieto / AntiGravity Workspace](https://github.com/gelminedi)
