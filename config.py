import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///' + str(BASE_DIR / 'nexus.db'))
SECRET_KEY = os.getenv('SECRET_KEY')
COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
