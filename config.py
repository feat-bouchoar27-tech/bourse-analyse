import os
from dotenv import load_dotenv

load_dotenv()

# Base de données PostgreSQL
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "bourse_analyse")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# Notifications (réutilise l'infra Telegram déjà en place sur le projet email)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Seuils par défaut pour les signaux (modifiables sans toucher au code)
RSI_SEUIL_SURACHAT = int(os.getenv("RSI_SEUIL_SURACHAT", 70))
RSI_SEUIL_SURVENTE = int(os.getenv("RSI_SEUIL_SURVENTE", 30))