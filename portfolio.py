from market_data import prix_actuel


def calculer_performance_position(position):
    """
    position: dict avec symbole, quantite, prix_achat (venant de la DB)
    Retourne la position enrichie avec valeur actuelle, gain/perte € et %.
    """
    symbole = position["symbole"]
    quantite = float(position["quantite"])
    prix_achat = float(position["prix_achat"])

    try:
        prix_actu = prix_actuel(symbole)
    except ValueError as e:
        return {**position, "erreur": str(e)}

    valeur_investie = round(quantite * prix_achat, 2)
    valeur_actuelle = round(quantite * prix_actu, 2)
    gain_perte_montant = round(valeur_actuelle - valeur_investie, 2)
    gain_perte_pourcentage = (
        round((gain_perte_montant / valeur_investie) * 100, 2)
        if valeur_investie != 0 else 0
    )

    return {
        **position,
        "prix_actuel": prix_actu,
        "valeur_investie": valeur_investie,
        "valeur_actuelle": valeur_actuelle,
        "gain_perte_montant": gain_perte_montant,
        "gain_perte_pourcentage": gain_perte_pourcentage,
    }


def calculer_performance_globale(positions):
    """Agrège la performance de toutes les positions du portefeuille."""
    positions_enrichies = [calculer_performance_position(p) for p in positions]

    total_investi = sum(
        p.get("valeur_investie", 0) for p in positions_enrichies if "erreur" not in p
    )
    total_actuel = sum(
        p.get("valeur_actuelle", 0) for p in positions_enrichies if "erreur" not in p
    )
    gain_perte_total = round(total_actuel - total_investi, 2)
    gain_perte_pourcentage_total = (
        round((gain_perte_total / total_investi) * 100, 2)
        if total_investi != 0 else 0
    )

    return {
        "positions": positions_enrichies,
        "total_investi": round(total_investi, 2),
        "total_actuel": round(total_actuel, 2),
        "gain_perte_total": gain_perte_total,
        "gain_perte_pourcentage_total": gain_perte_pourcentage_total,
    }