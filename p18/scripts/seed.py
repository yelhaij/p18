"""Génère 50 comptes, 200 publications et 140 relations FOLLOWS (données fictives, graine fixe).

Usage :  python scripts/seed.py
Attention : remplace les comptes (Neo4j) et les publications (MongoDB) existants.
"""
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import cypher, init_schema, posts  # noqa: E402

random.seed(42)

N_USERS, N_POSTS, N_FOLLOWS = 50, 200, 140

FIRST = ["Youssef", "Salma", "Hamza", "Imane", "Anas", "Sara", "Mehdi", "Khadija", "Omar", "Nadia",
         "Ayoub", "Hajar", "Yassine", "Meryem", "Bilal", "Zineb", "Reda", "Ghita", "Amine", "Loubna",
         "Karim", "Soukaina", "Ilyas", "Asmae", "Taha"]
LAST = ["Alaoui", "Benani", "El Idrissi", "Tazi", "Bennis", "Chraibi", "Lahlou", "Fassi", "Berrada", "Amrani",
        "Saidi", "Ouazzani", "Mansouri", "Kettani", "Rifi", "Zniber", "Haddad", "Naciri", "Skalli", "Bouazza"]
CITIES = ["Beni Mellal", "Casablanca", "Rabat", "Marrakech", "Fès", "Tanger", "Agadir", "Oujda"]
INTERESTS = ["sport", "musique", "cinema", "voyage", "cuisine", "tech", "lecture", "photo", "jeux", "art"]
EXTRA_TAGS = ["maroc", "actualite", "humour"]

POSTS_BY_TAG = {
    "sport": ["Séance de running ce matin, 10 km au lever du soleil.", "Match de foot entre amis ce soir, il manque encore deux joueurs.",
              "Je m'entraîne pour mon premier semi-marathon, des conseils ?"],
    "musique": ["Je réécoute le même album en boucle depuis trois jours.", "Quelqu'un connaît un bon professeur de guitare ?",
                "Concert découvert par hasard hier soir, quelle ambiance."],
    "cinema": ["Soirée film ce week-end, je cherche des idées de thrillers.", "Je viens de revoir un classique et il tient encore la route.",
               "Le dernier film que j'ai vu m'a laissé sans voix."],
    "voyage": ["Je prépare un road trip dans l'Atlas, des étapes à ne pas rater ?", "Le train de nuit reste mon moyen préféré pour voyager.",
               "Première fois à la mer cette année, ça fait un bien fou."],
    "cuisine": ["Tajine de poulet aux olives réussi du premier coup.", "Je teste une nouvelle recette de pastilla ce dimanche.",
                "Le meilleur thé à la menthe, c'est celui préparé à la maison."],
    "tech": ["Je me lance dans FastAPI, la documentation automatique est bluffante.", "Mon projet de base de données avance bien, les graphes sont addictifs.",
             "Petit rappel : sauvegardez vos fichiers avant de toucher aux partitions."],
    "lecture": ["Je termine un roman que je n'arrivais plus à lâcher.", "Mon objectif : un livre par semaine jusqu'à l'été.",
                "Quelqu'un a des suggestions de lectures sur l'histoire du Maghreb ?"],
    "photo": ["Lumière parfaite ce soir sur la ville, j'ai sorti l'appareil.", "Je débute en photo argentique, les premiers résultats surprennent.",
              "Balade photo dans la médina, quelques clichés à partager bientôt."],
    "jeux": ["Soirée jeux de société avec la famille, victoire serrée.", "Je cherche des partenaires pour un tournoi en ligne ce week-end.",
             "Un bon jeu de stratégie vaut toutes les séries du moment."],
    "art": ["Visite d'une exposition de peinture ce week-end, très inspirant.", "Je me remets au dessin, un croquis par jour.",
            "La calligraphie arabe, un art qui me fascine."],
    "maroc": ["Rien ne vaut une matinée d'été au souk, entre épices et couleurs.", "Fier de notre région, les cascades d'Ouzoud valent le détour."],
    "actualite": ["Journée chargée, je prends le temps de lire l'actualité du jour.", "À lire absolument cette semaine : un article sur l'énergie solaire."],
    "humour": ["Quand le code marche du premier coup, je me méfie.", "Lundi matin, mon café et moi avons une discussion sérieuse."],
}
COMMENTS = ["Super idée !", "Merci pour le partage.", "Je suis totalement d'accord.", "Bravo, continue comme ça.",
            "Ça donne envie d'essayer.", "Belle découverte, merci.", "On en reparle bientôt ?", "Excellent !",
            "Je viens de tester, c'est top.", "Tu as des détails ?", "Très inspirant.", "Haha, bien vu."]


def build_users() -> list[dict]:
    names = random.sample([f"{f} {l}" for f in FIRST for l in LAST], N_USERS)
    return [
        {"id": f"u{i}", "name": names[i - 1], "city": random.choice(CITIES),
         "interests": random.sample(INTERESTS, random.randint(2, 4))}
        for i in range(1, N_USERS + 1)
    ]


def build_follows(users: list[dict]) -> list[dict]:
    """70 % des abonnements relient des comptes qui partagent un intérêt : le graphe a une vraie structure."""
    pairs: set[tuple[str, str]] = set()
    while len(pairs) < N_FOLLOWS:
        a = random.choice(users)
        if random.random() < 0.7:
            pool = [u for u in users if u["id"] != a["id"] and set(u["interests"]) & set(a["interests"])]
        else:
            pool = [u for u in users if u["id"] != a["id"]]
        pairs.add((a["id"], random.choice(pool)["id"]))
    return [{"a": a, "b": b} for a, b in sorted(pairs)]


def build_posts(users: list[dict]) -> list[dict]:
    now = datetime.now(timezone.utc)
    ids = [u["id"] for u in users]
    docs = []
    for _ in range(N_POSTS):
        author = random.choice(users)
        main = random.choice(author["interests"]) if random.random() < 0.85 else random.choice(EXTRA_TAGS)
        tags = [main] + ([random.choice(EXTRA_TAGS)] if random.random() < 0.25 else [])
        created = now - timedelta(minutes=random.randint(5, 60 * 24 * 30))
        likers = random.sample(ids, random.randint(0, 15))
        docs.append({
            "author_id": author["id"],
            "content": random.choice(POSTS_BY_TAG[main]),
            "tags": list(dict.fromkeys(tags)),
            "created_at": created,
            "likes": len(likers),
            "liked_by": likers,
            "comments": [
                {"user_id": random.choice(ids), "text": random.choice(COMMENTS),
                 "date": created + timedelta(minutes=random.randint(1, 600))}
                for _ in range(random.randint(0, 4))
            ],
        })
    return docs


def main() -> None:
    init_schema()
    cypher("MATCH (n:User) DETACH DELETE n")
    cypher("MATCH (n:Interest) DETACH DELETE n")
    posts.delete_many({})

    users = build_users()
    follows = build_follows(users)

    cypher("UNWIND $rows AS r CREATE (:User {id: r.id, name: r.name, city: r.city})", rows=users)
    cypher(
        """
        UNWIND $rows AS r
        MATCH (u:User {id: r.id})
        UNWIND r.interests AS interest
        MERGE (i:Interest {name: interest})
        MERGE (u)-[:INTERESTED_IN]->(i)
        """,
        rows=users,
    )
    cypher(
        """
        UNWIND $pairs AS p
        MATCH (a:User {id: p.a}), (b:User {id: p.b})
        MERGE (a)-[r:FOLLOWS]->(b)
        ON CREATE SET r.since = datetime()
        """,
        pairs=follows,
    )
    posts.insert_many(build_posts(users))

    n_users = cypher("MATCH (u:User) RETURN count(u) AS n")[0]["n"]
    n_follows = cypher("MATCH (:User)-[f:FOLLOWS]->(:User) RETURN count(f) AS n")[0]["n"]
    print(f"OK : {n_users} comptes, {posts.count_documents({})} publications, {n_follows} relations")


if __name__ == "__main__":
    main()
