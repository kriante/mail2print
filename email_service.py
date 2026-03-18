import imaplib
import smtplib
import email
import base64
import re
import os
from email.header import decode_header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from auth_service import AuthService


class EmailService:
    """
    Handles all inbound (IMAP) and outbound (SMTP) email operations.
    Supports both classical password authentication and Google OAuth2 (XOAUTH2).
    """

    def __init__(self, settings, logger_fn=None):
        self.settings = settings
        self.user = settings["email_user"]
        self.auth_svc = AuthService()
        self.logger = logger_fn or print

    # ------------------------------------------------------------------
    # IMAP – Receive emails
    # ------------------------------------------------------------------

    def fetch_new_emails(self):
        """
        Connects to the IMAP server, searches for unread emails addressed to the
        configured alias (if any), downloads PDF attachments, and marks each
        email as read.

        Returns:
            list[dict]: Each dict has keys: id, from, subject, attachments, msg_obj.
                        Returns [] on error.
        """
        try:
            mail = imaplib.IMAP4_SSL(self.settings["imap_server"], self.settings["imap_port"])
            self._imap_login(mail)
            mail.select('inbox')

            # Build search criterion: UNSEEN + optional alias filter
            criterion = '(UNSEEN'
            alias = self.settings.get("email_alias", "").strip()
            if alias:
                criterion += f' TO "{alias}"'
            criterion += ')'

            status, messages = mail.search(None, criterion)
            if status != 'OK':
                return []

            email_ids = messages[0].split()
            processed = []

            for e_id in email_ids:
                status, data = mail.fetch(e_id, '(RFC822)')
                if status != 'OK':
                    continue

                msg = email.message_from_bytes(data[0][1])
                attachments = self._extract_pdf_attachments(msg)

                # Mark as read immediately to avoid reprocessing on next poll
                mail.store(e_id, '+FLAGS', '\\Seen')

                processed.append({
                    'id': e_id,
                    'from': msg['From'],
                    'subject': msg['Subject'],
                    'attachments': attachments,
                    'msg_obj': msg,
                })

            mail.logout()
            return processed

        except Exception as e:
            self.logger(f"Error en IMAP: {e}", color="red")
            return []

    def _imap_login(self, mail):
        """Authenticates against the IMAP server using OAuth2 or password."""
        if self.auth_svc.is_authenticated():
            auth_string = self.auth_svc.get_auth_string(self.user)
            mail.authenticate('XOAUTH2', lambda x: auth_string)
        else:
            mail.login(self.user, self.settings["email_pass"])

    def _extract_pdf_attachments(self, msg):
        """
        Walks a MIME message and saves all PDF attachments to the temp directory.

        Returns:
            list[str]: Absolute paths to the saved PDF files.
        """
        temp_dir = self.settings["temp_dir"]
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)

        attachments = []
        for part in msg.walk():
            if part.get_content_maintype() == 'multipart':
                continue

            raw_filename = part.get_filename()
            if not raw_filename:
                continue

            filename = self._decode_mime_filename(raw_filename)
            self.logger(f"Archivo detectado: {filename}")

            if not filename.lower().endswith('.pdf'):
                continue

            # Strip characters invalid in Windows file names
            safe_name = re.sub(r'[\\/*?:"<>|]', "", filename)
            filepath = os.path.join(temp_dir, safe_name)
            with open(filepath, 'wb') as f:
                f.write(part.get_payload(decode=True))
            attachments.append(filepath)

        return attachments

    @staticmethod
    def _decode_mime_filename(raw_filename):
        """Decodes MIME-encoded filenames (e.g. =?utf-8?B?...?=)."""
        decoded = ""
        for text, charset in decode_header(raw_filename):
            if isinstance(text, bytes):
                decoded += text.decode(charset or 'utf-8', errors='replace')
            else:
                decoded += str(text)
        return decoded

    # ------------------------------------------------------------------
    # SMTP – Send confirmation emails
    # ------------------------------------------------------------------

    def send_response(self, to_email, original_subject, success, filename, printer_status=""):
        """
        Sends a confirmation / error email back to the sender after processing their print job.

        Args:
            to_email (str): Recipient address.
            original_subject (str): Subject of the original email.
            success (bool): Whether the print job succeeded.
            filename (str): Name of the printed file.
            printer_status (str): Human-readable printer status message.
        """
        try:
            server = smtplib.SMTP(self.settings["smtp_server"], self.settings["smtp_port"])
            server.starttls()
            self._smtp_login(server)

            msg = MIMEMultipart()
            msg['From'] = self.user
            msg['To'] = to_email
            msg['Subject'] = f"RE: {original_subject} - {filename}"

            outcome = "se envió correctamente a la impresora." if success else "NO se pudo enviar a la impresora."
            body = f"El archivo {filename} {outcome}\n"
            if printer_status:
                body += f"\nEstado del trabajo de impresión: {printer_status}"

            msg.attach(MIMEText(body, 'plain'))
            server.send_message(msg)
            server.quit()

        except Exception as e:
            self.logger(f"Error en SMTP: {e}", color="red")

    def _smtp_login(self, server):
        """Authenticates against the SMTP server using OAuth2 or password."""
        if self.auth_svc.is_authenticated():
            auth_string = self.auth_svc.get_auth_string(self.user)
            server.docmd('AUTH', 'XOAUTH2 ' + base64.b64encode(auth_string.encode()).decode())
        else:
            server.login(self.user, self.settings["email_pass"])
