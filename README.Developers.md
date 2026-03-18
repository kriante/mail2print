# Mail2Print — Developer Guide 🛠️

Este documento está dirigido a desarrolladores que quieran clonar, ejecutar, modificar o empaquetar Mail2Print desde el código fuente.

---

## Arquitectura del Proyecto

```
mail2print/
├── main.py              # Punto de entrada: tray, single-instance guard, daemon loop
├── gui.py               # Ventana CustomTkinter (UI completa)
├── email_service.py     # Cliente IMAP/SMTP (recepción y respuesta de correos)
├── printer_service.py   # Envío a impresora, detección de formato de papel
├── auth_service.py      # Autenticación Google OAuth2 (XOAUTH2)
├── config_manager.py    # Persistencia de configuración (settings.json)
├── assets/
│   ├── icon.ico              # Ícono de la aplicación (Windows EXE)
│   ├── icon_active.png       # Ícono del tray cuando el daemon está corriendo
│   ├── icon_inactive.png     # Ícono del tray cuando el daemon está detenido
│   └── SumatraPDF/
│       └── SumatraPDF-3.5.2-64.exe   # Motor de impresión silenciosa (bundled)
├── credentials.json     # ⚠️ NO subir a Git — credenciales OAuth2 de Google Cloud
├── token.json           # ⚠️ NO subir a Git — token de sesión OAuth2
├── settings.json        # ⚠️ NO subir a Git — configuración del usuario local
├── .gitignore
├── requirements.txt
├── LICENSE
├── README.md            # Guía para el usuario final
└── README.Developers.md # Este archivo
```

### Flujo de ejecución

```
main.py
  ├── check_single_instance()   → Bloquea segunda instancia (lock file)
  ├── ConfigApp (gui.py)        → Ventana de configuración CustomTkinter
  │     └── toggle_daemon()     → Lanza daemon_loop() en hilo separado
  ├── run_tray()                → Ícono del reloj del sistema (pystray)
  └── daemon_loop()
        ├── EmailService.fetch_new_emails()   → IMAP: busca correos no leídos
        ├── PrinterService.print_pdf()        → Imprime y monitorea el job
        └── EmailService.send_response()      → SMTP: confirma al remitente
```

---

## Requisitos de Desarrollo

- **Python 3.10+** (se recomienda 3.12)
- **Windows 10/11 64-bit** (obligatorio: usa APIs Win32)

### Dependencias Python

```bash
pip install -r requirements.txt
```

Contenido de `requirements.txt`:
```
customtkinter>=5.2.0
pillow>=10.0.0
pystray>=0.19.0
pywin32>=306
PyPDF2>=3.0.0
google-auth>=2.20.0
google-auth-oauthlib>=1.0.0
google-api-python-client>=2.90.0
pyinstaller>=6.0.0
```

---

## Configuración antes de correr por primera vez

### 1. Configurar `credentials.json` (para OAuth2 de Google)

Si el usuario va a usar autenticación OAuth2 (botón "Vincular con Google"):

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un proyecto nuevo o usa uno existente
3. En **APIs y servicios → Credenciales**, crea una credencial tipo **"ID de cliente de OAuth 2.0"**
4. Tipo de aplicación: **"Aplicación de escritorio"**
5. Descarga el archivo JSON y renómbralo a `credentials.json`
6. Colócalo en la raíz del proyecto (mismo nivel que `main.py`)
7. En **APIs y servicios → Biblioteca**, activa la API **"Gmail API"**
8. En **Pantalla de consentimiento OAuth**, agrega el scope: `https://mail.google.com/`

> ⚠️ **Importante**: Si la app está en modo "Testing" en Google Cloud, solo los correos 
> de usuarios en la lista de prueba podrán autenticarse.  
> Para producción con usuarios externos, la app debe pasar el proceso de verificación de Google.

### 2. Alternativa: contraseña de aplicación de Gmail

Si prefieres no usar OAuth2, el usuario puede ingresar directamente una 
**contraseña de aplicación** generada en la cuenta de Google:

1. Habilitar verificación en 2 pasos en la cuenta Gmail
2. Ir a **Cuenta → Seguridad → Contraseñas de aplicaciones**
3. Generar contraseña para "Otro (nombre personalizado)"
4. Ingresarla en el campo `Password` de la interfaz

En este caso **no se necesita `credentials.json`**.

### 3. SumatraPDF (motor de impresión)

El ejecutable de SumatraPDF debe estar en:
```
assets/SumatraPDF/SumatraPDF-3.5.2-64.exe
```

Descárgalo de [sumatrapdfreader.org](https://www.sumatrapdfreader.org/download-free-pdf-viewer).  
Si no existe, `PrinterService` hace fallback al spooler nativo de Windows (`ShellExecute printto`).

---

## Ejecutar en modo desarrollo

```bash
python main.py
```

Los logs aparecen en la consola y en la ventana de la aplicación.

---

## Empaquetar con PyInstaller

### One-Dir (recomendado para entornos corporativos)

Genera una **carpeta** con el `.exe` y todas las dependencias visibles — no se descomprime en `%TEMP%`, lo cual evita bloqueos de antivirus corporativos (WatchGuard, CrowdStrike, etc.).

```bash
pyinstaller --noconfirm --onedir --windowed \
  --icon "assets/icon.ico" \
  --name "Mail2Print" \
  --add-data "C:\path\to\site-packages\customtkinter;customtkinter" \
  --add-data "assets;assets" \
  --hidden-import googleapiclient.discovery \
  --hidden-import google_auth_oauthlib.flow \
  --hidden-import win32timezone \
  main.py
```

> Reemplaza `C:\path\to\site-packages\customtkinter` con la ruta real de tu entorno.  
> Puedes obtenerla con: `python -c "import customtkinter, os; print(os.path.dirname(customtkinter.__file__))"`

### One-File (solo para distribución libre, no corporativa)

```bash
pyinstaller --noconfirm --onefile --windowed \
  --icon "assets/icon.ico" \
  --name "Mail2Print" \
  --add-data "C:\path\to\site-packages\customtkinter;customtkinter" \
  --add-data "assets;assets" \
  --hidden-import googleapiclient.discovery \
  --hidden-import google_auth_oauthlib.flow \
  --hidden-import win32timezone \
  main.py
```

### Archivos de salida

```
dist/
└── Mail2Print/            # One-Dir: enviar esta carpeta completa al usuario
    ├── Mail2Print.exe     # Ejecutable principal
    ├── _internal/         # Dependencias empaquetadas
    └── assets/            # Íconos y SumatraPDF
```

> Tras la compilación, coloca `credentials.json` en la misma carpeta que `Mail2Print.exe`  
> si el usuario va a usar OAuth2.

---

## Archivos que NUNCA deben subirse a Git

| Archivo | Razón |
|---------|-------|
| `credentials.json` | Credenciales privadas de Google Cloud |
| `token.json` | Token de sesión OAuth2 del usuario |
| `settings.json` | Configuración local con email y contraseña |
| `temp_pdfs/` | PDFs temporales de impresión |
| `build/` | Carpeta de compilación de PyInstaller |
| `dist/` | Carpeta con el ejecutable compilado |

El `.gitignore` del proyecto ya excluye todos estos archivos.

---

## Notas de arquitectura importantes

### ¿Por qué CustomTkinter y no Flet?

Mail2Print fue originalmente desarrollado con Flet. Se migró a CustomTkinter porque:
- **Flet** embebe un motor Flutter/Chromium que se descomprime en `%AppData%/Temp` al
  ejecutarse, comportamiento que los antivirus corporativos (especialmente WatchGuard)
  bloquean como un "Dropper".
- **CustomTkinter** dibuja la interfaz usando las APIs nativas de Windows (Tkinter/Win32),
  sin procesos auxiliares ni descompresión en carpetas temporales.

### Single-instance guard

`check_single_instance()` en `main.py` usa un archivo de lock en `%TEMP%` para evitar que
el usuario arranque dos copias del daemon. Si detecta otra instancia viva, muestra un
diálogo de confirmación antes de matarla.

### Detección de formato de papel

`PrinterService._detect_print_settings()` lee la altura del primer bloque `mediabox` del PDF
usando PyPDF2. Los documentos con dimensión máxima > 850 pt (~11.8 in) son tratados como
Folio/Oficio (`paperkind=14`). El resto se imprime como Carta.

---

## Contribuciones

Pull requests son bienvenidos. Por favor:
1. Crea un branch con nombre descriptivo (`fix/smtp-auth`, `feat/multi-attachment`, etc.)
2. Incluye al menos una descripción clara del cambio en el PR
3. Asegúrate de que `python main.py` corre sin errores antes de hacer push

---

## Licencia

MIT License — Ver archivo `LICENSE`.
