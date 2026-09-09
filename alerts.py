from datetime import datetime, timedelta

import database
import portfolio
from notifications import envoyer_telegram

# Ne pas renvoyer la meme alerte plus d'une fois par periode (evite le spam
# si le seuil reste depasse pendant plusieurs verifications consecutives).
DELAI_MIN_ENTRE_ALERTES = timedelta(hours=12)


def verifier_alertes():
    """
    Parcourt les alertes actives, calcule la performance actuelle de chaque
    position concernee, et envoie une notification Telegram si le seuil
    (gain ou perte, en %) est franchi et n'a pas deja ete signale recemment.

    Retourne la liste des alertes declenchees lors de cet appel (pour affichage).
    """
    positions = database.get_portefeuille()
    performance = portfolio.calculer_performance_globale(positions)
    alertes = database.get_alertes_actives()

    declenchees = []

    for alerte in alertes:
        position = next(
            (p for p in performance["positions"] if p["symbole"] == alerte["symbole"] and "erreur" not in p),
            None,
        )
        if not position:
            continue

        pourcentage = position["gain_perte_pourcentage"]
        seuil = float(alerte["seuil_pourcentage"])
        type_alerte = alerte["type_alerte"]

        seuil_franchi = (
            (type_alerte == "perte" and pourcentage <= -abs(seuil)) or
            (type_alerte == "gain" and pourcentage >= abs(seuil))
        )
        if not seuil_franchi:
            continue

        derniere_alerte = alerte.get("derniere_alerte_envoyee")
        if derniere_alerte and (datetime.now() - derniere_alerte) < DELAI_MIN_ENTRE_ALERTES:
            continue  # deja alertee recemment, on n'embete pas l'utilisateur

        emoji = "🔴" if type_alerte == "perte" else "🟢"
        message = (
            f"{emoji} ALERTE PORTEFEUILLE — {alerte['symbole']}\n"
            f"Variation actuelle : {pourcentage:+.2f}%\n"
            f"Seuil configuré ({type_alerte}) : {seuil}%\n"
            f"Prix actuel : {position.get('prix_actuel')}"
        )
        succes = envoyer_telegram(message)
        if succes:
            database.marquer_alerte_envoyee(alerte["id"])
            declenchees.append({
                "symbole": alerte["symbole"],
                "type_alerte": type_alerte,
                "pourcentage": pourcentage,
                "seuil": seuil,
            })

    return declenchees