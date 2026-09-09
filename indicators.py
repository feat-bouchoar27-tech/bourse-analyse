def calculer_sma(df, periode=20):
    """Moyenne mobile simple."""
    return df["Close"].rolling(window=periode).mean()


def calculer_ema(df, periode=12):
    """Moyenne mobile exponentielle."""
    return df["Close"].ewm(span=periode, adjust=False).mean()


def calculer_rsi(df, periode=14):
    """Relative Strength Index (0-100)."""
    delta = df["Close"].diff()
    gain = delta.where(delta > 0, 0)
    perte = -delta.where(delta < 0, 0)
    moyenne_gain = gain.rolling(window=periode).mean()
    moyenne_perte = perte.rolling(window=periode).mean()
    rs = moyenne_gain / moyenne_perte
    rsi = 100 - (100 / (1 + rs))
    return rsi


def calculer_macd(df):
    """MACD = EMA12 - EMA26, ligne de signal = EMA9 du MACD."""
    ema_12 = calculer_ema(df, 12)
    ema_26 = calculer_ema(df, 26)
    macd = ema_12 - ema_26
    signal = macd.ewm(span=9, adjust=False).mean()
    return macd, signal


def calculer_tous_indicateurs(df):
    """
    Retourne un dict avec la dernière valeur de chaque indicateur.
    Pratique pour renvoyer directement en JSON via l'API Flask.
    """
    sma_20 = calculer_sma(df, 20)
    rsi_14 = calculer_rsi(df, 14)
    macd, macd_signal = calculer_macd(df)

    def derniere_valeur(serie):
        val = serie.iloc[-1]
        return round(float(val), 4) if val == val else None  # NaN check

    return {
        "sma_20": derniere_valeur(sma_20),
        "rsi_14": derniere_valeur(rsi_14),
        "macd": derniere_valeur(macd),
        "macd_signal": derniere_valeur(macd_signal),
    }