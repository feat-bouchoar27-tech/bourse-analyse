import yfinance as yf


def recuperer_historique(symbole, periode="3mo"):
    """
    Récupère l'historique des cours pour un symbole boursier.
    periode: '1mo', '3mo', '6mo', '1y', etc.
    """
    ticker = yf.Ticker(symbole)
    df = ticker.history(period=periode)
    if df.empty:
        raise ValueError(f"Aucune donnée trouvée pour le symbole '{symbole}'. "
                          f"Vérifie qu'il est correctement orthographié (ex: AAPL, MSFT).")
    return df


def prix_actuel(symbole):
    ticker = yf.Ticker(symbole)
    df = ticker.history(period="1d")
    if df.empty:
        raise ValueError(f"Impossible de récupérer le prix actuel pour '{symbole}'.")
    return round(float(df["Close"].iloc[-1]), 2)


def infos_action(symbole):
    """Nom, secteur, devise — utile pour affichage dans le dashboard."""
    ticker = yf.Ticker(symbole)
    try:
        info = ticker.info
        return {
            "symbole": symbole.upper(),
            "nom": info.get("shortName", symbole.upper()),
            "secteur": info.get("sector", "N/A"),
            "devise": info.get("currency", "N/A"),
        }
    except Exception:
        # yfinance peut échouer à récupérer .info selon les cas (limite API, symbole invalide)
        return {"symbole": symbole.upper(), "nom": symbole.upper(), "secteur": "N/A", "devise": "N/A"}