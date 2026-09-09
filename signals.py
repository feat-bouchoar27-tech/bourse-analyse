from config import RSI_SEUIL_SURACHAT, RSI_SEUIL_SURVENTE


def generer_signal_rsi(rsi_valeur):
    if rsi_valeur is None:
        return "indisponible"
    if rsi_valeur > RSI_SEUIL_SURACHAT:
        return "surachat"
    elif rsi_valeur < RSI_SEUIL_SURVENTE:
        return "survente"
    return "normal"


def generer_signal_tendance(macd_valeur, macd_signal_valeur):
    if macd_valeur is None or macd_signal_valeur is None:
        return "indisponible"
    if macd_valeur > macd_signal_valeur:
        return "haussiere"
    elif macd_valeur < macd_signal_valeur:
        return "baissiere"
    return "neutre"


def generer_synthese(indicateurs):
    """
    Combine les signaux en une synthèse lisible.
    Reste volontairement basé sur des règles simples et transparentes
    (pas un modèle prédictif) — à documenter clairement dans le rapport.
    """
    signal_rsi = generer_signal_rsi(indicateurs.get("rsi_14"))
    signal_tendance = generer_signal_tendance(
        indicateurs.get("macd"), indicateurs.get("macd_signal")
    )
    return {
        "signal_rsi": signal_rsi,
        "signal_tendance": signal_tendance,
        "avertissement": "Analyse informative basée sur des règles techniques. "
                          "Ne constitue pas un conseil d'investissement personnalisé.",
    }