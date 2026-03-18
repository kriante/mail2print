import customtkinter as ctk
from tkinter import messagebox
from config_manager import load_settings, save_settings
from printer_service import PrinterService
from auth_service import AuthService
import threading
import time

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class ConfigApp(ctk.CTk):
    def __init__(self, on_start_daemon_callback, stop_event=None):
        super().__init__()
        
        self.settings = load_settings()
        self.on_start_daemon = on_start_daemon_callback
        self.daemon_thread = None
        self.running = False
        self.stop_event = stop_event or threading.Event()
        self.tray_update_fn = None
        
        self.title("Mail2Print - Configuración nativa")
        self.geometry("450x850")
        self.resizable(False, False)
        
        self.protocol("WM_DELETE_WINDOW", self.hide_window)
        
        self._build_ui()
    
    def hide_window(self):
        self.withdraw()
        
    def show_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def log(self, message, color="white"):
        now = time.strftime("%H:%M:%S")
        log_text = f"[{now}] {message}\n"
        
        try:
            self.logs_view.configure(state="normal")
            self.logs_view.insert("end", log_text)
            self.logs_view.see("end")
            self.logs_view.configure(state="disabled")
        except:
            pass

    def _build_ui(self):
        self.main_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True)

        # Email settings
        email_frame = ctk.CTkFrame(self.main_container)
        email_frame.pack(pady=5, padx=15, fill="x")
        
        ctk.CTkLabel(email_frame, text="Configuración de Correo", font=ctk.CTkFont(weight="bold", size=15)).pack(pady=2)
        
        self.email_user = ctk.CTkEntry(email_frame, placeholder_text="Email (Usuario)", width=380)
        self.email_user.insert(0, self.settings.get("email_user", ""))
        self.email_user.pack(pady=2)
        
        self.email_alias = ctk.CTkEntry(email_frame, placeholder_text="Alias de Correo (opcional)", width=380)
        self.email_alias.insert(0, self.settings.get("email_alias", ""))
        self.email_alias.pack(pady=2)
        
        self.email_pass = ctk.CTkEntry(email_frame, placeholder_text="Password / App Password", show="*", width=380)
        self.email_pass.insert(0, self.settings.get("email_pass", ""))
        self.email_pass.pack(pady=2)
        
        auth_row = ctk.CTkFrame(email_frame, fg_color="transparent")
        auth_row.pack(pady=2, fill="x")
        
        self.btn_google = ctk.CTkButton(auth_row, text="Vincular con Google", fg_color="red", hover_color="darkred", command=self.on_google_auth_click)
        self.btn_google.pack(side="left", padx=5)
        ctk.CTkLabel(auth_row, text="O contraseña arriba", font=ctk.CTkFont(size=11)).pack(side="left", padx=5)
        
        serv_row1 = ctk.CTkFrame(email_frame, fg_color="transparent")
        serv_row1.pack(pady=2, fill="x")
        self.imap_server = ctk.CTkEntry(serv_row1, placeholder_text="Servidor IMAP", width=180)
        self.imap_server.insert(0, self.settings.get("imap_server", ""))
        self.imap_server.pack(side="left", padx=5)
        
        self.imap_port = ctk.CTkEntry(serv_row1, placeholder_text="Puerto IMAP", width=180)
        self.imap_port.insert(0, str(self.settings.get("imap_port", "")))
        self.imap_port.pack(side="right", padx=5)
        
        serv_row2 = ctk.CTkFrame(email_frame, fg_color="transparent")
        serv_row2.pack(pady=2, fill="x")
        self.smtp_server = ctk.CTkEntry(serv_row2, placeholder_text="Servidor SMTP", width=180)
        self.smtp_server.insert(0, self.settings.get("smtp_server", ""))
        self.smtp_server.pack(side="left", padx=5)
        
        self.smtp_port = ctk.CTkEntry(serv_row2, placeholder_text="Puerto SMTP", width=180)
        self.smtp_port.insert(0, str(self.settings.get("smtp_port", "")))
        self.smtp_port.pack(side="right", padx=5)
        
        # Printer settings
        print_frame = ctk.CTkFrame(self.main_container)
        print_frame.pack(pady=5, padx=15, fill="x")
        
        ctk.CTkLabel(print_frame, text="Configuración de Impresión", font=ctk.CTkFont(weight="bold", size=15)).pack(pady=2)
        
        printers = PrinterService.get_available_printers()
        self.printer_dropdown = ctk.CTkOptionMenu(print_frame, values=printers if printers else ["N/A"], width=380)
        if self.settings.get("printer_name") in printers:
            self.printer_dropdown.set(self.settings.get("printer_name"))
        elif printers:
            self.printer_dropdown.set(printers[0])
        self.printer_dropdown.pack(pady=2)
        
        self.poll_interval = ctk.CTkEntry(print_frame, placeholder_text="Intervalo (seg)", width=380)
        self.poll_interval.insert(0, str(self.settings.get("poll_interval", "60")))
        self.poll_interval.pack(pady=2)
        
        self.status_label = ctk.CTkLabel(self.main_container, text="Estado: Detenido", text_color="red", font=ctk.CTkFont(weight="bold", size=14))
        self.status_label.pack(fill="x", pady=5)

        # Action Buttons
        btn_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        btn_frame.pack(pady=2)
        
        ctk.CTkButton(btn_frame, text="Guardar", command=self.on_save_click, width=140).pack(side="left", padx=5)
        self.btn_toggle = ctk.CTkButton(btn_frame, text="Iniciar Daemon", fg_color="green", hover_color="darkgreen", command=self.toggle_daemon, width=140)
        self.btn_toggle.pack(side="left", padx=5)
        
        # Logs
        log_frame = ctk.CTkFrame(self.main_container)
        log_frame.pack(pady=5, padx=15, fill="x", expand=False)
        
        log_top = ctk.CTkFrame(log_frame, fg_color="transparent")
        log_top.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(log_top, text="Logs Tiempo Real", font=ctk.CTkFont(weight="bold", size=12)).pack(side="left")
        ctk.CTkButton(log_top, text="Limpiar", width=60, command=self.clear_logs, height=22).pack(side="right")
        
        self.logs_view = ctk.CTkTextbox(log_frame, height=200)
        self.logs_view.pack(padx=5, pady=2, fill="x", expand=False)
        self.logs_view.configure(state="disabled")

    def clear_logs(self):
        self.logs_view.configure(state="normal")
        self.logs_view.delete("1.0", "end")
        self.logs_view.configure(state="disabled")

    def on_save_click(self):
        try:
            self.settings.update({
                "email_user": self.email_user.get(),
                "email_alias": self.email_alias.get(),
                "email_pass": self.email_pass.get(),
                "imap_server": self.imap_server.get(),
                "imap_port": int(self.imap_port.get()),
                "smtp_server": self.smtp_server.get(),
                "smtp_port": int(self.smtp_port.get()),
                "poll_interval": int(self.poll_interval.get()),
                "printer_name": self.printer_dropdown.get()
            })
            save_settings(self.settings)
        except ValueError:
            messagebox.showerror("Error", "Revisa que los puertos e intervalo sean números.")

    def on_google_auth_click(self):
        if not self.email_user.get():
            messagebox.showwarning("Aviso", "Ingresa tu email primero en el campo Correo")
            return
        
        try:
            self.log("Iniciando autenticación con Google...")
            auth = AuthService()
            auth.get_credentials()
            self.log("Autenticación exitosa", color="green")
            self.btn_google.configure(text="Google Vinculado", state="disabled", fg_color="green")
        except Exception as ex:
            self.log(f"Error en Login: {ex}", color="red")

    def toggle_daemon(self):
        if not self.running:
            self.stop_event.clear()
            self.on_save_click()
            self.running = True
            
            self.status_label.configure(text="Estado: Ejecutando...", text_color="green")
            self.btn_toggle.configure(text="Detener Daemon", fg_color="red", hover_color="darkred")
            
            self.daemon_thread = threading.Thread(
                target=self.on_start_daemon, 
                args=(self.settings, self.log), 
                daemon=True
            )
            self.daemon_thread.start()
            self.log("Daemon iniciado", color="blue")
            
            if self.tray_update_fn:
                self.tray_update_fn(True)
                
            # Ocultar
            self.after(500, self.hide_window)
        else:
            self.running = False
            self.stop_event.set()
            if self.tray_update_fn:
                self.tray_update_fn(False)
            
            self.status_label.configure(text="Estado: Detenido", text_color="red")
            self.btn_toggle.configure(text="Iniciar Daemon", fg_color="green", hover_color="darkgreen")
            self.log("Daemon detenido", color="red")
