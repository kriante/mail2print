import json
import os
import logging

logger = logging.getLogger(__name__)

SETTINGS_FILE = 'settings.json'

DEFAULT_SETTINGS = {
    "imap_server": "imap.gmail.com",
    "imap_port": 993,
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "email_user": "",
    "email_pass": "",
    "email_alias": "",
    "printer_name": "",
    "poll_interval": 60,
    "temp_dir": "temp_pdfs"
}


def load_settings():
    """
    Loads settings from SETTINGS_FILE.
    Any missing keys are filled with DEFAULT_SETTINGS values.
    Returns DEFAULT_SETTINGS if the file is missing or corrupt.
    """
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                user_settings = json.load(f)
            return {**DEFAULT_SETTINGS, **user_settings}
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Could not read {SETTINGS_FILE}: {e}. Using defaults.")
    return DEFAULT_SETTINGS.copy()


def save_settings(settings):
    """
    Persists the given settings dict to SETTINGS_FILE as formatted JSON.

    Args:
        settings (dict): The settings to save.
    """
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)
