import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID


def envoyer_telegram(message: str):
    """
    Envoie une notification via le bot Telegram.
    Ne bloque jamais le reste de l'application si l'envoi echoue
    (reseau, token invalide, etc.) — meme logique que le projet email.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("   ⚠️  Telegram non configuré (TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID manquant dans .env)")
        return False
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        reponse = requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": message}, timeout=10)
        if reponse.status_code == 200:
            print("   📲 Alerte Telegram envoyée")
            return True
        else:
            print(f"   ⚠️  Telegram a répondu avec une erreur : {reponse.status_code} - {reponse.text}")
            return False
    except Exception as e:
        print(f"   ⚠️  Impossible d'envoyer la notification Telegram : {e}")
        return False