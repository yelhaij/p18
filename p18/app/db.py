"""Connexions aux deux moteurs NoSQL : MongoDB (documents) et Neo4j (graphe)."""
from neo4j import GraphDatabase
from pymongo import MongoClient

from . import config

mongo_client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=3000)
mongo = mongo_client[config.MONGO_DB]
posts = mongo["posts"]

neo4j_driver = GraphDatabase.driver(
    config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
)


def cypher(query: str, **params) -> list[dict]:
    """Exécute une requête Cypher et renvoie une liste de dictionnaires."""
    with neo4j_driver.session() as session:
        return [record.data() for record in session.run(query, **params)]


def init_schema() -> None:
    """Crée les index MongoDB et les contraintes Neo4j (idempotent)."""
    existing_keys = {tuple(info["key"]) for info in posts.index_information().values()}
    for keys in (
        [("author_id", 1), ("created_at", -1)],  # fil d'actualité
        [("created_at", -1)],
        [("tags", 1)],  # statistiques par tag
    ):
        if tuple(keys) not in existing_keys:
            posts.create_index(keys)
    cypher("CREATE CONSTRAINT user_id IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE")
    cypher("CREATE CONSTRAINT interest_name IF NOT EXISTS FOR (i:Interest) REQUIRE i.name IS UNIQUE")


def check_connections() -> dict:
    """État des deux bases, pour la route /health."""
    status = {}
    try:
        mongo_client.admin.command("ping")
        status["mongodb"] = "ok"
    except Exception as exc:  # noqa: BLE001
        status["mongodb"] = f"erreur ({type(exc).__name__})"
    try:
        neo4j_driver.verify_connectivity()
        cypher("RETURN 1 AS ok")
        status["neo4j"] = "ok"
    except Exception as exc:  # noqa: BLE001
        status["neo4j"] = f"erreur ({type(exc).__name__})"
    return status
