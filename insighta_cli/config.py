import json
from pathlib import Path

CONFIG_DIR = Path.home() / '.insighta'
CREDENTIALS_FILE = CONFIG_DIR / 'credentials.json'

def save_credentials(data):
    CONFIG_DIR.mkdir(exist_ok=True)
    with open(CREDENTIALS_FILE, 'w') as f:
        json.dump(data, f)

def load_credentials():
    if not CREDENTIALS_FILE.exists():
        return None
    with open(CREDENTIALS_FILE, 'r') as f:
        return json.load(f)

def clear_credentials():
    if CREDENTIALS_FILE.exists():
        CREDENTIALS_FILE.unlink()