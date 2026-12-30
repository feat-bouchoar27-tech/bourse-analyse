# Bourse Analyse — Dashboard d'analyse boursière

Application web d'analyse boursière : consultation d'actions, calcul d'indicateurs techniques, signaux automatisés, et suivi de portefeuille personnalisé avec alertes.

Projet complémentaire réalisé dans le cadre d'un stage élève-ingénieur EIGSI Casablanca (spécialité AIBD), à la demande du tuteur entreprise, en réponse à un besoin de suivi de placements financiers.

## Fonctionnalités

### Marché américain — récupération automatique
Recherche d'une action par son symbole (ex: `AAPL`, `MSFT`). Les cours (temps réel et historique) sont récupérés automatiquement via l'API gratuite Yahoo Finance (bibliothèque `yfinance`).

### Marché marocain — import manuel
Yahoo Finance ne couvre pas la Bourse de Casablanca. Après une recherche documentée de 7 solutions gratuites automatisées (toutes infructueuses — voir rapport), la solution retenue est un import manuel : le fichier des cours est téléchargé depuis le site officiel [casablanca-bourse.com](https://casablanca-bourse.com) (page Data → Cours), puis importé dans l'application (formats `.xlsx` et `.csv` pris en charge, avec détection automatique du séparateur). Une fois importé, les calculs s'exécutent automatiquement, comme pour le marché américain.

### Indicateurs techniques
- **SMA 20** (moyenne mobile simple) — tendance générale
- **RSI 14** (indice de force relative) — détection de surachat/survente
- **MACD** — détection de tendance haussière/baissière
- Signaux automatiques accompagnés d'un avertissement rappelant qu'il s'agit d'une analyse informative, pas d'un conseil d'investissement

### Portefeuille personnalisé
Ajout de positions (symbole, quantité, prix d'achat, date), calcul automatique de la performance (valeur actuelle, gain/perte en montant et en pourcentage).

### Watchlist
Sauvegarde d'actions favorites pour un accès rapide, sans avoir à ressaisir leur symbole.

### Alertes Telegram
Configuration de seuils de gain/perte par position ; notification automatique via le bot Telegram (même infrastructure que le projet Agent Email) lorsqu'un seuil est franchi, avec protection anti-spam (pas plus d'une alerte par 12h pour le même seuil).

### Interface
Thème sombre, design responsive (mobile et desktop), animations légères.

## Stack technique

- Python + Flask
- PostgreSQL
- `yfinance` (marché américain)
- `pandas`, `openpyxl` (traitement des fichiers importés)
- HTML/CSS/JavaScript (SVG fait maison pour les graphiques, sans dépendance CDN externe)
- API Telegram (notifications)

## Installation

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

Copier `.env.example` en `.env` et remplir les identifiants (PostgreSQL, Telegram).

Créer la base de données avant le premier lancement :

```sql
CREATE DATABASE bourse_analyse;
```

## Lancement

```bash
python app.py
```

Dashboard accessible sur `http://127.0.0.1:5001`.

## Import d'une action marocaine

1. Aller sur [casablanca-bourse.com](https://casablanca-bourse.com) → Market Data → Cours
2. Sélectionner l'instrument (Actions), la période souhaitée, puis lancer la recherche
3. Télécharger le fichier
4. Depuis le dashboard, section « Marché marocain », importer le fichier téléchargé

## Sécurité

Les identifiants (mot de passe PostgreSQL, token Telegram) sont stockés exclusivement dans `.env`, exclu du dépôt Git (`.gitignore`). Ne jamais committer ce fichier.

## Auteure

AIT BOUCHOAR Fatima Ezzahra — EIGSI Casablanca, 4ème année AIBD
Stage élève-ingénieur — Famasser (CLEDOR), 2026

## Contexte

Application développée pendant mon stage d'ingénieure IA & Data chez Famasser (CLEDOR), à Casablanca, en 2026.
