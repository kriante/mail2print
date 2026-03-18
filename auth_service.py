import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

# Alcances (Scopes) requeridos para leer correos y enviar respuestas
SCOPES = [
    'https://mail.google.com/', # Acceso completo a IMAP/SMTP
]

TOKEN_FILE = 'token.json'
CREDENTIALS_FILE = 'credentials.json'

class AuthService:
    def __init__(self):
        self.creds = None

    def get_credentials(self):
        """Obtiene credenciales válidas del usuario, ya sea del storage o via login."""
        if os.path.exists(TOKEN_FILE):
            self.creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        
        # Si no hay credenciales válidas, let's login
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                if not os.path.exists(CREDENTIALS_FILE):
                    raise FileNotFoundError(f"No se encontró el archivo {CREDENTIALS_FILE}. Por favor descárgalo de Google Cloud Console.")
                
                flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
                self.creds = flow.run_local_server(port=0)
            
            # Guardar el token para la próxima vez
            with open(TOKEN_FILE, 'w') as token:
                token.write(self.creds.to_json())
        
        return self.creds

    def get_auth_string(self, user_email):
        """Genera el string XOAUTH2 para autenticación."""
        creds = self.get_credentials()
        return f"user={user_email}\x01auth=Bearer {creds.token}\x01\x01"

    @staticmethod
    def is_authenticated():
        return os.path.exists(TOKEN_FILE)
