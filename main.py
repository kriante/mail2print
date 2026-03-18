import os
import sys
import threading
import time
import ctypes
import subprocess
import tempfile
import logging

import customtkinter as ctk
import pystray
from PIL import Image

from email_service import EmailService
from printer_service import PrinterService
from config_manager import load_settings
from gui import ConfigApp

# ---------------------------------------------------------------------------
# Logging setup (console + optional file for compiled builds)
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("mail2print")

# ---------------------------------------------------------------------------
# Single-instance guard
# ---------------------------------------------------------------------------
LOCK_FILE = os.path.join(tempfile.gettempdir(), "mail2print_daemon.lock")


def check_single_instance():
    """
    Prevents more than one running instance of Mail2Print at a time.
    Uses a PID lock file and tasklist verification.
    If another instance is found, asks the user whether to force-close it.
    """
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, "r") as f:
                pid = f.read().strip()

            if pid.isdigit():
                output = subprocess.check_output(
                    f'tasklist /FI "PID eq {pid}" /NH',
                    shell=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                ).decode('utf-8', errors='ignore')

                is_alive = (
                    str(pid) in output and
                    any(kw in output.lower() for kw in ("python", "mail", "print"))
                )

                if is_alive:
                    answer = ctypes.windll.user32.MessageBoxW(
                        0,
                        (
                            "Mail2Print ya se está ejecutando en segundo plano.\n"
                            "(Revisa los íconos junto al reloj de Windows).\n\n"
                            "¿Deseas FORZAR EL CIERRE de la versión anterior?"
                        ),
                        "Mail2Print – Instancia en ejecución",
                        0x00000004 | 0x00000030,  # MB_YESNO | MB_ICONWARNING
                    )
                    if answer == 6:  # IDYES
                        subprocess.run(
                            f'taskkill /F /PID {pid} /T',
                            shell=True, creationflags=subprocess.CREATE_NO_WINDOW
                        )
                        subprocess.run(
                            'taskkill /F /IM Mail2Print.exe /T',
                            shell=True, creationflags=subprocess.CREATE_NO_WINDOW
                        )
                        time.sleep(1)
                    else:
                        sys.exit(0)
        except Exception as e:
            logger.warning(f"Error checking lock file: {e}")

    # Write current PID
    try:
        with open(LOCK_FILE, "w") as f:
            f.write(str(os.getpid()))
    except OSError as e:
        logger.warning(f"Could not write lock file: {e}")


# ---------------------------------------------------------------------------
# Resource path helper (dev vs PyInstaller)
# ---------------------------------------------------------------------------

def resource_path(relative_path):
    """Returns the absolute path to a bundled resource, compatible with PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# ---------------------------------------------------------------------------
# Daemon loop
# ---------------------------------------------------------------------------

stop_event = threading.Event()


def daemon_loop(settings, logger_fn):
    """
    Main polling loop. Runs in a background thread.
    Periodically checks for new unread emails, downloads PDF attachments,
    prints them, and sends a confirmation/error reply to the sender.

    Args:
        settings (dict): Current application settings.
        logger_fn (callable): GUI log function (message, color=...).
    """
    logger_fn("Iniciando bucle de monitoreo...")
    email_svc = EmailService(settings, logger_fn=logger_fn)
    printer_svc = PrinterService(settings["printer_name"])

    os.makedirs(settings["temp_dir"], exist_ok=True)

    try:
        while not stop_event.is_set():
            logger_fn("Buscando correos nuevos...")
            emails = email_svc.fetch_new_emails()

            for em in emails:
                logger_fn(f"Nuevo correo de: {em['from']}")
                if not em['attachments']:
                    continue

                for pdf in em['attachments']:
                    filename = os.path.basename(pdf)
                    logger_fn(f"Imprimiendo: {filename}...")
                    success, status_msg = printer_svc.print_pdf(pdf)
                    logger_fn(f"Estado: {status_msg}")
                    email_svc.send_response(em['from'], em['subject'], success, filename, status_msg)

                    # Remove temp file after printing
                    try:
                        time.sleep(2)
                        os.remove(pdf)
                    except OSError:
                        pass

            # Interruptible wait between polls
            for _ in range(settings["poll_interval"]):
                if stop_event.is_set():
                    break
                time.sleep(1)

    except Exception as e:
        logger_fn(f"Error crítico en Daemon: {e}", color="red")
        logger.exception("Daemon loop crashed")


# ---------------------------------------------------------------------------
# System tray
# ---------------------------------------------------------------------------

def run_tray(app_instance):
    """
    Sets up and runs the system tray icon.
    Must be called in a background thread after the CTk window is ready.
    """
    time.sleep(1)  # Give CustomTkinter a moment to fully initialize

    image_inactive = Image.open(resource_path("assets/icon_inactive.png"))
    image_active   = Image.open(resource_path("assets/icon_active.png"))

    def update_icon(is_active):
        icon.icon = image_active if is_active else image_inactive

    def on_open_config(icon, item):
        app_instance.after(0, app_instance.show_window)

    def on_exit(icon, item):
        stop_event.set()
        icon.stop()
        app_instance.after(0, app_instance.destroy)
        os._exit(0)

    menu = pystray.Menu(
        pystray.MenuItem("Configuración", on_open_config),
        pystray.MenuItem("Salir", on_exit),
    )
    icon = pystray.Icon("Mail2Print", image_inactive, "Mail2Print", menu)
    app_instance.tray_update_fn = update_icon
    icon.run()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    check_single_instance()
    app = ConfigApp(daemon_loop, stop_event=stop_event)
    threading.Thread(target=run_tray, args=(app,), daemon=True).start()
    app.mainloop()


if __name__ == "__main__":
    main()
