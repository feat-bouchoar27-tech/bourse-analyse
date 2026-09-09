from flask import Flask, jsonify, request, render_template
from datetime import date

import database
import market_data
import indicators
import signals
import portfolio
import marche_marocain
import alerts

app = Flask(__name__)


# ---------- Page principale ----------

@app.route("/")
def dashboard():
    return render_template("dashboard.html")


# ---------- Marché : consultation d'une action ----------

@app.route("/api/marche/<symbole>")
def api_marche_symbole(symbole):
    """
    Retourne le prix actuel, les indicateurs techniques et les signaux
    pour un symbole donné (ex: /api/marche/AAPL).
    """
    try:
        df = market_data.recuperer_historique(symbole, periode="3mo")
        infos = market_data.infos_action(symbole)
        indics = indicators.calculer_tous_indicateurs(df)
        synthese = signals.generer_synthese(indics)
        prix = market_data.prix_actuel(symbole)

        return jsonify({
            "symbole": symbole.upper(),
            "nom": infos["nom"],
            "secteur": infos["secteur"],
            "devise": infos["devise"],
            "prix_actuel": prix,
            "indicateurs": indics,
            "signaux": synthese,
        })
    except ValueError as e:
        return jsonify({"erreur": str(e)}), 404
    except Exception as e:
        return jsonify({"erreur": f"Erreur inattendue : {str(e)}"}), 500


@app.route("/api/marche/<symbole>/historique")
def api_marche_historique(symbole):
    """Retourne l'historique brut des cours (pour tracer un graphique)."""
    periode = request.args.get("periode", "3mo")
    try:
        df = market_data.recuperer_historique(symbole, periode=periode)
        historique = [
            {
                "date": index.strftime("%Y-%m-%d"),
                "ouverture": round(float(row["Open"]), 2),
                "cloture": round(float(row["Close"]), 2),
                "plus_haut": round(float(row["High"]), 2),
                "plus_bas": round(float(row["Low"]), 2),
                "volume": int(row["Volume"]),
            }
            for index, row in df.iterrows()
        ]
        return jsonify({"symbole": symbole.upper(), "historique": historique})
    except ValueError as e:
        return jsonify({"erreur": str(e)}), 404


# ---------- Marché marocain (import manuel CSV) ----------

@app.route("/api/maroc/importer", methods=["POST"])
def api_importer_csv_maroc():
    if "fichier" not in request.files:
        return jsonify({"erreur": "Aucun fichier envoyé."}), 400

    fichier = request.files["fichier"]
    if fichier.filename == "":
        return jsonify({"erreur": "Aucun fichier sélectionné."}), 400

    try:
        contenu = fichier.read()
        lignes = marche_marocain.parser_fichier_casablanca(contenu, fichier.filename)
        nb_importees = database.importer_cours_marocains(lignes)
        tickers_importes = sorted(set(l["ticker"] for l in lignes))
        return jsonify({
            "message": f"{nb_importees} ligne(s) importée(s).",
            "tickers": tickers_importes,
        }), 201
    except ValueError as e:
        return jsonify({"erreur": str(e)}), 400
    except Exception as e:
        return jsonify({"erreur": f"Erreur lors de l'import : {str(e)}"}), 500


@app.route("/api/maroc/tickers")
def api_get_tickers_maroc():
    return jsonify(database.get_tickers_marocains())


@app.route("/api/maroc/<ticker>")
def api_marche_maroc(ticker):
    try:
        resultat = marche_marocain.calculer_indicateurs_maroc(ticker)
        return jsonify(resultat)
    except ValueError as e:
        return jsonify({"erreur": str(e)}), 404


@app.route("/api/maroc/<ticker>/historique")
def api_historique_maroc(ticker):
    try:
        historique = marche_marocain.historique_maroc(ticker)
        return jsonify({"ticker": ticker.upper(), "historique": historique})
    except ValueError as e:
        return jsonify({"erreur": str(e)}), 404


# ---------- Alertes portefeuille (Telegram) ----------

@app.route("/api/alertes", methods=["GET"])
def api_get_alertes():
    return jsonify(database.get_alertes_actives())


@app.route("/api/alertes", methods=["POST"])
def api_ajouter_alerte():
    data = request.get_json()
    symbole = data.get("symbole", "").strip().upper()
    type_alerte = data.get("type_alerte")
    seuil = data.get("seuil_pourcentage")

    if not symbole or type_alerte not in ("gain", "perte") or seuil is None:
        return jsonify({"erreur": "symbole, type_alerte (gain/perte) et seuil_pourcentage sont requis."}), 400

    nouvel_id = database.ajouter_alerte(symbole, type_alerte, seuil)
    return jsonify({"id": nouvel_id, "message": "Alerte créée."}), 201


@app.route("/api/alertes/<int:alerte_id>", methods=["DELETE"])
def api_supprimer_alerte(alerte_id):
    succes = database.supprimer_alerte(alerte_id)
    if not succes:
        return jsonify({"erreur": "Alerte introuvable."}), 404
    return jsonify({"message": "Alerte supprimée."})


@app.route("/api/alertes/verifier", methods=["POST"])
def api_verifier_alertes():
    """Vérifie tous les seuils maintenant et envoie les notifications Telegram si besoin."""
    try:
        declenchees = alerts.verifier_alertes()
        return jsonify({
            "message": f"{len(declenchees)} alerte(s) déclenchée(s).",
            "alertes": declenchees,
        })
    except Exception as e:
        return jsonify({"erreur": f"Erreur lors de la vérification : {str(e)}"}), 500


# ---------- Actions suivies (watchlist) ----------

@app.route("/api/actions", methods=["GET"])
def api_get_actions_suivies():
    return jsonify(database.get_actions_suivies())


@app.route("/api/actions/<int:action_id>", methods=["DELETE"])
def api_supprimer_action_suivie(action_id):
    succes = database.supprimer_action_suivie(action_id)
    if not succes:
        return jsonify({"erreur": "Action introuvable."}), 404
    return jsonify({"message": "Action retirée de la watchlist."})


@app.route("/api/actions", methods=["POST"])
def api_ajouter_action_suivie():
    data = request.get_json()
    symbole = data.get("symbole", "").strip().upper()
    if not symbole:
        return jsonify({"erreur": "Le symbole est requis."}), 400

    # Vérifie que le symbole existe réellement avant de l'ajouter
    try:
        infos = market_data.infos_action(symbole)
    except Exception:
        return jsonify({"erreur": f"Symbole '{symbole}' introuvable."}), 404

    nouvel_id = database.ajouter_action_suivie(symbole, infos["nom"])
    if nouvel_id is None:
        return jsonify({"erreur": "Ce symbole est déjà suivi."}), 409

    return jsonify({"id": nouvel_id, "symbole": symbole, "nom": infos["nom"]}), 201


# ---------- Portefeuille ----------

@app.route("/api/portefeuille", methods=["GET"])
def api_get_portefeuille():
    positions = database.get_portefeuille()
    performance = portfolio.calculer_performance_globale(positions)
    return jsonify(performance)


@app.route("/api/portefeuille", methods=["POST"])
def api_ajouter_position():
    data = request.get_json()
    symbole = data.get("symbole", "").strip().upper()
    quantite = data.get("quantite")
    prix_achat = data.get("prix_achat")
    date_achat = data.get("date_achat", str(date.today()))

    if not symbole or quantite is None or prix_achat is None:
        return jsonify({"erreur": "symbole, quantite et prix_achat sont requis."}), 400

    nouvel_id = database.ajouter_position(symbole, quantite, prix_achat, date_achat)
    return jsonify({"id": nouvel_id, "message": "Position ajoutée."}), 201


@app.route("/api/portefeuille/<int:position_id>", methods=["DELETE"])
def api_supprimer_position(position_id):
    succes = database.supprimer_position(position_id)
    if not succes:
        return jsonify({"erreur": "Position introuvable."}), 404
    return jsonify({"message": "Position supprimée."})


if __name__ == "__main__":
    database.init_db()
    app.run(port=5001, debug=True)