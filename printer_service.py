import win32print
import win32api
import time
import os
import sys
import subprocess
import traceback

import PyPDF2


def resource_path(relative_path):
    """Get absolute path to a resource. Works in dev mode and when bundled with PyInstaller."""
    try:
        base_path = sys._MEIPASS  # PyInstaller temp folder
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class PrinterService:
    """Handles all printing operations, including paper detection and job monitoring."""

    def __init__(self, printer_name=None):
        self.printer_name = printer_name or win32print.GetDefaultPrinter()

    @staticmethod
    def get_available_printers():
        """Returns a list of all locally available and connected printers."""
        printers = win32print.EnumPrinters(
            win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
        )
        return [p[2] for p in printers]

    def _get_folio_paper_name(self, p_name):
        """
        Attempts to find the Folio/Legal paper name for the given printer.
        Folio = 8.5x13in = DMPAPER_FOLIO (ID 14).
        Falls back to a generic name if not found.
        """
        try:
            names = win32print.DeviceCapabilities(p_name, '', 16)  # DC_PAPERNAMES
            sizes = win32print.DeviceCapabilities(p_name, '', 2)   # DC_PAPERS
            for name, size in zip(names, sizes):
                if size == 14:  # ID exacto DMPAPER_FOLIO
                    return name
            for name, size in zip(names, sizes):
                if ('8,5' in name or '8.5' in name) and '13' in name:
                    return name
        except Exception:
            pass
        return "8.5x13in"

    def _detect_print_settings(self, file_path):
        """
        Reads PDF dimensions to select appropriate print settings.
        - If document height > 850 points (~11.8 inches), it's Folio/Legal → uses paperkind=14.
        - Otherwise, defaults to Letter with auto-shrink.
        """
        try:
            with open(file_path, 'rb') as pdf_file:
                reader = PyPDF2.PdfReader(pdf_file)
                if reader.pages:
                    page = reader.pages[0]
                    height = float(page.mediabox.height)
                    width = float(page.mediabox.width)
                    if max(height, width) > 850:
                        return "paperkind=14,shrink"
        except Exception as e:
            traceback.print_exc()
        return "paper=letter,shrink"

    def print_pdf(self, file_path):
        """
        Sends a PDF file to the configured printer.
        Uses SumatraPDF (bundled in assets/) if available, falls back to Windows Shell.

        Returns:
            (bool, str): (success, status_message)
        """
        h_printer = None
        try:
            # --- Pre-flight: check printer state ---
            h_printer = win32print.OpenPrinter(self.printer_name)
            printer_info = win32print.GetPrinter(h_printer, 2)
            p_status = printer_info['Status']
            critical_states = (
                win32print.PRINTER_STATUS_OFFLINE |
                win32print.PRINTER_STATUS_ERROR |
                win32print.PRINTER_STATUS_PAPER_OUT
            )
            if p_status & critical_states:
                return False, f"Impresora en estado crítico: {self._parse_printer_status(p_status)}"

            # --- Snapshot of existing jobs before sending ---
            jobs_before = win32print.EnumJobs(h_printer, 0, -1, 1)
            ids_before = {j['JobId'] for j in jobs_before}

            # --- Choose print method ---
            sumatra_path = resource_path(os.path.join("assets", "SumatraPDF", "SumatraPDF-3.5.2-64.exe"))
            if os.path.exists(sumatra_path):
                print_settings = self._detect_print_settings(file_path)
                subprocess.run(
                    [
                        sumatra_path,
                        "-print-to", printer_info["pPrinterName"],
                        "-print-settings", print_settings,
                        "-silent", file_path
                    ],
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
            else:
                # Fallback: Windows Shell printto verb
                params = (
                    f'"{printer_info["pPrinterName"]}" '
                    f'"{printer_info["pDriverName"]}" '
                    f'"{printer_info["pPortName"]}"'
                )
                win32api.ShellExecute(0, "printto", file_path, params, ".", 0)

            # --- Monitor print queue (up to 30 seconds) ---
            found_job = False
            last_status = 0
            for _ in range(60):  # 60 × 0.5s = 30s
                time.sleep(0.5)
                try:
                    jobs_after = win32print.EnumJobs(h_printer, 0, -1, 1)
                except Exception:
                    return False, "Error crítico: Se perdió la conexión con el spooler de la impresora"

                current_job = None
                for job in jobs_after:
                    if job['JobId'] not in ids_before:
                        current_job = job
                        found_job = True
                        break

                if current_job:
                    status_val = current_job['Status']
                    last_status = status_val
                    error_bits = (
                        win32print.JOB_STATUS_ERROR |
                        win32print.JOB_STATUS_OFFLINE |
                        win32print.JOB_STATUS_PAPEROUT |
                        win32print.JOB_STATUS_BLOCKED_DEVQ |
                        win32print.JOB_STATUS_USER_INTERVENTION
                    )
                    if status_val & error_bits:
                        return False, f"Fallo en cola: {self._parse_status(status_val)}"
                    if status_val & win32print.JOB_STATUS_PRINTED:
                        return True, "Impreso correctamente"

                elif found_job:
                    # Job processed and removed from queue by Windows → success
                    return True, "Trabajo procesado y enviado al hardware"

            # Timeout
            if found_job:
                return False, f"Trabajo atascado: {self._parse_status(last_status)} (posible impresora offline)"
            return False, "Error: El trabajo nunca llegó a la cola de impresión"

        except Exception as e:
            return False, f"Error de Hardware: {str(e)}"
        finally:
            if h_printer:
                win32print.ClosePrinter(h_printer)

    def _parse_printer_status(self, status):
        """Translates a printer status bitmask into a human-readable string."""
        status_map = {
            win32print.PRINTER_STATUS_PAUSED: "Pausada",
            win32print.PRINTER_STATUS_ERROR: "Error",
            win32print.PRINTER_STATUS_PAPER_JAM: "Atasco de papel",
            win32print.PRINTER_STATUS_PAPER_OUT: "Sin papel",
            win32print.PRINTER_STATUS_OFFLINE: "Offline (Desconectada)",
            win32print.PRINTER_STATUS_BUSY: "Ocupada",
            win32print.PRINTER_STATUS_PRINTING: "Imprimiendo",
            win32print.PRINTER_STATUS_NOT_AVAILABLE: "No disponible",
            win32print.PRINTER_STATUS_TONER_LOW: "Tóner bajo",
            win32print.PRINTER_STATUS_NO_TONER: "Sin tóner",
            win32print.PRINTER_STATUS_DOOR_OPEN: "Puerta abierta",
        }
        return ", ".join(v for k, v in status_map.items() if status & k) or "Lista"

    def _parse_status(self, status):
        """Translates a print job status bitmask into a human-readable string."""
        status_map = {
            win32print.JOB_STATUS_PAUSED: "Pausado",
            win32print.JOB_STATUS_ERROR: "Error",
            win32print.JOB_STATUS_SPOOLING: "Enviando...",
            win32print.JOB_STATUS_PRINTING: "Imprimiendo",
            win32print.JOB_STATUS_OFFLINE: "Offline",
            win32print.JOB_STATUS_PAPEROUT: "Sin papel",
            win32print.JOB_STATUS_PRINTED: "Impreso",
            win32print.JOB_STATUS_DELETED: "Eliminado",
            win32print.JOB_STATUS_BLOCKED_DEVQ: "Bloqueado (Cola llena/Error)",
            win32print.JOB_STATUS_USER_INTERVENTION: "Necesita intervención",
        }
        return ", ".join(v for k, v in status_map.items() if status & k) or "En cola"
