import psycopg2
import psycopg2.extras
from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD


def get_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )


def init_db():
    """Crée les tables si elles n'existent pas encore."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS actions_suivies (
            id SERIAL PRIMARY KEY,
            symbole VARCHAR(10) NOT NULL UNIQUE,
            nom VARCHAR(100),
            date_ajout TIMESTAMP DEFAULT NOW()
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS portefeuille (
            id SERIAL PRIMARY KEY,
            symbole VARCHAR(10) NOT NULL,
            quantite NUMERIC(10,4) NOT NULL,
            prix_achat NUMERIC(10,2) NOT NULL,
            date_achat DATE NOT NULL,
            date_creation TIMESTAMP DEFAULT NOW()
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS alertes_portefeuille (
            id SERIAL PRIMARY KEY,
            symbole VARCHAR(10) NOT NULL,
            type_alerte VARCHAR(20),
            seuil_pourcentage NUMERIC(5,2),
            active BOOLEAN DEFAULT TRUE,
            date_creation TIMESTAMP DEFAULT NOW()
        );
    """)
    # Colonne ajoutée après coup : évite de renvoyer la même alerte en boucle.
    cur.execute("""
        ALTER TABLE alertes_portefeuille
        ADD COLUMN IF NOT EXISTS derniere_alerte_envoyee TIMESTAMP;
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cours_marocains (
            id SERIAL PRIMARY KEY,
            ticker VARCHAR(15) NOT NULL,
            nom_instrument VARCHAR(150),
            date_seance DATE NOT NULL,
            ouverture NUMERIC(12,2),
            cloture NUMERIC(12,2),
            plus_haut NUMERIC(12,2),
            plus_bas NUMERIC(12,2),
            volume BIGINT,
            date_import TIMESTAMP DEFAULT NOW(),
            UNIQUE(ticker, date_seance)
        );
    """)
    conn.commit()
    cur.close()
    conn.close()


# ---------- Cours marocains (import manuel) ----------

def importer_cours_marocains(lignes):
    """
    lignes: liste de dicts avec ticker, nom_instrument, date_seance (date),
    ouverture, cloture, plus_haut, plus_bas, volume.
    Insère ou met à jour (upsert) chaque ligne.
    Retourne le nombre de lignes effectivement importées.
    """
    conn = get_connection()
    cur = conn.cursor()
    compteur = 0
    for ligne in lignes:
        cur.execute(
            """INSERT INTO cours_marocains
               (ticker, nom_instrument, date_seance, ouverture, cloture, plus_haut, plus_bas, volume)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (ticker, date_seance) DO UPDATE SET
                 nom_instrument = EXCLUDED.nom_instrument,
                 ouverture = EXCLUDED.ouverture,
                 cloture = EXCLUDED.cloture,
                 plus_haut = EXCLUDED.plus_haut,
                 plus_bas = EXCLUDED.plus_bas,
                 volume = EXCLUDED.volume;""",
            (ligne["ticker"], ligne.get("nom_instrument"), ligne["date_seance"],
             ligne.get("ouverture"), ligne.get("cloture"), ligne.get("plus_haut"),
             ligne.get("plus_bas"), ligne.get("volume")),
        )
        compteur += 1
    conn.commit()
    cur.close()
    conn.close()
    return compteur


def get_cours_marocains(ticker):
    """Retourne l'historique complet d'un ticker marocain, trié par date croissante."""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """SELECT * FROM cours_marocains WHERE ticker = %s ORDER BY date_seance ASC;""",
        (ticker.upper(),),
    )
    resultats = cur.fetchall()
    cur.close()
    conn.close()
    return resultats


def get_tickers_marocains():
    """Retourne la liste des tickers marocains actuellement importés, avec leur dernier cours."""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT DISTINCT ON (ticker) ticker, nom_instrument, date_seance, cloture
        FROM cours_marocains
        ORDER BY ticker, date_seance DESC;
    """)
    resultats = cur.fetchall()
    cur.close()
    conn.close()
    return resultats


# ---------- Actions suivies ----------

def ajouter_action_suivie(symbole, nom=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO actions_suivies (symbole, nom)
           VALUES (%s, %s)
           ON CONFLICT (symbole) DO NOTHING
           RETURNING id;""",
        (symbole.upper(), nom),
    )
    resultat = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return resultat[0] if resultat else None


def get_actions_suivies():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM actions_suivies ORDER BY date_ajout DESC;")
    resultats = cur.fetchall()
    cur.close()
    conn.close()
    return resultats


def supprimer_action_suivie(action_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM actions_suivies WHERE id = %s;", (action_id,))
    lignes_affectees = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    return lignes_affectees > 0


# ---------- Portefeuille ----------

def ajouter_position(symbole, quantite, prix_achat, date_achat):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO portefeuille (symbole, quantite, prix_achat, date_achat)
           VALUES (%s, %s, %s, %s) RETURNING id;""",
        (symbole.upper(), quantite, prix_achat, date_achat),
    )
    nouvel_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return nouvel_id


def get_portefeuille():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM portefeuille ORDER BY date_creation DESC;")
    resultats = cur.fetchall()
    cur.close()
    conn.close()
    return resultats


def supprimer_position(position_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM portefeuille WHERE id = %s;", (position_id,))
    lignes_affectees = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    return lignes_affectees > 0


# ---------- Alertes portefeuille (Telegram) ----------

def ajouter_alerte(symbole, type_alerte, seuil_pourcentage):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO alertes_portefeuille (symbole, type_alerte, seuil_pourcentage)
           VALUES (%s, %s, %s) RETURNING id;""",
        (symbole.upper(), type_alerte, seuil_pourcentage),
    )
    nouvel_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return nouvel_id


def get_alertes_actives():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM alertes_portefeuille WHERE active = TRUE ORDER BY date_creation DESC;")
    resultats = cur.fetchall()
    cur.close()
    conn.close()
    return resultats


def supprimer_alerte(alerte_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM alertes_portefeuille WHERE id = %s;", (alerte_id,))
    lignes_affectees = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    return lignes_affectees > 0


def marquer_alerte_envoyee(alerte_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE alertes_portefeuille SET derniere_alerte_envoyee = NOW() WHERE id = %s;", (alerte_id,))
    conn.commit()
    cur.close()
    conn.close()