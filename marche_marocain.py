import csv
import io
import pandas as pd
from datetime import datetime

import database
import indicators
import signals


def _normaliser_colonne(nom_colonne):
    return str(nom_colonne).strip().lower().replace("é", "e").replace("è", "e")


def _parse_nombre(valeur):
    if valeur is None:
        return None
    if isinstance(valeur, (int, float)):
        return float(valeur)
    valeur = str(valeur).strip()
    if valeur in ("", "none", "-", "—", "n/a") or valeur.lower() in ("none", "n/a"):
        return None
    try:
        return float(valeur.replace(" ", "").replace(",", "."))
    except ValueError:
        return None


def _ligne_vers_dict(ligne_norm):
    """Convertit une ligne normalisée (dict de colonnes) vers le format attendu par la base."""
    date_str = str(ligne_norm.get("seance") or ligne_norm.get("date") or "").strip()
    if not date_str:
        return None

    # Gère à la fois '27/07/2026' (texte) et une vraie date Excel déjà convertie
    if "/" in date_str:
        date_seance = datetime.strptime(date_str, "%d/%m/%Y").date()
    else:
        date_seance = pd.to_datetime(date_str).date()

    ticker = str(ligne_norm.get("ticker") or "").strip().upper()
    if not ticker:
        return None
    nom_instrument = str(ligne_norm.get("instrument") or "").strip()

    return {
        "ticker": ticker,
        "nom_instrument": nom_instrument,
        "date_seance": date_seance,
        "ouverture": _parse_nombre(ligne_norm.get("ouverture")),
        "cloture": _parse_nombre(ligne_norm.get("dernier cours") or ligne_norm.get("cloture")),
        "plus_haut": _parse_nombre(ligne_norm.get("+haut du jour") or ligne_norm.get("plus haut")),
        "plus_bas": _parse_nombre(ligne_norm.get("+bas du jour") or ligne_norm.get("plus bas")),
        "volume": int(_parse_nombre(
            ligne_norm.get("nombre de titres echanges")
            or ligne_norm.get("titres echanges")
            or ligne_norm.get("volume")
        ) or 0),
    }


def parser_fichier_casablanca(contenu_octets, nom_fichier):
    """
    Parse un fichier exporté depuis casablanca-bourse.com (page Instruments),
    au format .xlsx ou .csv. Colonnes attendues :
    Séance, Instrument, Ticker, Ouverture, Dernier Cours, +haut du jour, +bas du jour, Nombre de titres échangés

    contenu_octets: contenu brut du fichier (bytes).
    nom_fichier: nom original du fichier (pour détecter l'extension).
    Retourne une liste de dicts prêts pour database.importer_cours_marocains().
    """
    extension = nom_fichier.lower().rsplit(".", 1)[-1] if "." in nom_fichier else ""

    lignes = []

    if extension in ("xlsx", "xls"):
        df = pd.read_excel(io.BytesIO(contenu_octets))
        df.columns = [_normaliser_colonne(c) for c in df.columns]
        for _, ligne_brute in df.iterrows():
            ligne_dict = _ligne_vers_dict(ligne_brute.to_dict())
            if ligne_dict:
                lignes.append(ligne_dict)

    elif extension == "csv":
        texte = contenu_octets.decode("utf-8-sig")
        # Le site officiel exporte parfois avec des virgules, parfois avec des
        # points-virgules (format régional Excel FR) — on détecte automatiquement.
        premiere_ligne = texte.splitlines()[0] if texte.splitlines() else ""
        separateur = ";" if premiere_ligne.count(";") > premiere_ligne.count(",") else ","

        lecteur = csv.DictReader(io.StringIO(texte), delimiter=separateur)
        for ligne_brute in lecteur:
            ligne_norm = {_normaliser_colonne(k): v for k, v in ligne_brute.items() if k}
            try:
                ligne_dict = _ligne_vers_dict(ligne_norm)
                if ligne_dict:
                    lignes.append(ligne_dict)
            except (ValueError, AttributeError):
                continue
    else:
        raise ValueError(f"Format de fichier non supporté : '.{extension}'. Utilise un fichier .xlsx ou .csv.")

    if not lignes:
        raise ValueError(
            "Aucune ligne valide trouvée dans le fichier. "
            "Vérifie que le fichier contient bien les colonnes Séance, Ticker, Ouverture, Dernier Cours."
        )

    return lignes


def calculer_indicateurs_maroc(ticker):
    """
    Calcule les indicateurs et signaux pour un ticker marocain,
    à partir des données précédemment importées en base.
    """
    donnees = database.get_cours_marocains(ticker)
    if not donnees:
        raise ValueError(f"Aucune donnée importée pour le ticker '{ticker}'. Importe d'abord un fichier CSV.")

    df = pd.DataFrame(donnees)
    df = df.rename(columns={"cloture": "Close"})
    df["Close"] = df["Close"].astype(float)

    indics = indicators.calculer_tous_indicateurs(df)
    synthese = signals.generer_synthese(indics)

    derniere_ligne = donnees[-1]

    return {
        "ticker": ticker.upper(),
        "nom": derniere_ligne.get("nom_instrument") or ticker.upper(),
        "devise": "MAD",
        "prix_actuel": float(derniere_ligne["cloture"]),
        "date_dernier_cours": str(derniere_ligne["date_seance"]),
        "nombre_seances": len(donnees),
        "indicateurs": indics,
        "signaux": synthese,
    }


def historique_maroc(ticker):
    """Retourne l'historique brut (pour graphique) d'un ticker marocain."""
    donnees = database.get_cours_marocains(ticker)
    if not donnees:
        raise ValueError(f"Aucune donnée importée pour le ticker '{ticker}'.")

    return [
        {
            "date": str(d["date_seance"]),
            "ouverture": float(d["ouverture"]) if d["ouverture"] is not None else None,
            "cloture": float(d["cloture"]),
            "plus_haut": float(d["plus_haut"]) if d["plus_haut"] is not None else None,
            "plus_bas": float(d["plus_bas"]) if d["plus_bas"] is not None else None,
            "volume": d["volume"],
        }
        for d in donnees
    ]