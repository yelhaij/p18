"""Neo4j : utilisateurs, abonnements, intérêts et recommandations (requêtes Cypher).

Modèle de graphe :
    (:User {id, name, city}) -[:FOLLOWS {since}]-> (:User)
    (:User) -[:INTERESTED_IN]-> (:Interest {name})
"""
from .db import cypher


# ---------- Utilisateurs ----------
def user_exists(uid: str) -> bool:
    return bool(cypher("MATCH (u:User {id: $id}) RETURN u.id AS id", id=uid))


def create_user(uid: str, name: str, city: str, interests: list[str]) -> None:
    cypher(
        """
        CREATE (u:User {id: $id, name: $name, city: $city})
        WITH u
        UNWIND $interests AS interest
        MERGE (i:Interest {name: interest})
        MERGE (u)-[:INTERESTED_IN]->(i)
        """,
        id=uid, name=name, city=city, interests=interests,
    )


def list_users() -> list[dict]:
    return cypher("MATCH (u:User) RETURN u.id AS id, u.name AS name, u.city AS city ORDER BY u.name")


def get_profile(uid: str) -> dict | None:
    rows = cypher(
        """
        MATCH (u:User {id: $id})
        RETURN u.id AS id, u.name AS name, u.city AS city,
               COUNT { (u)-[:FOLLOWS]->() } AS following,
               COUNT { ()-[:FOLLOWS]->(u) } AS followers,
               [(u)-[:INTERESTED_IN]->(i) | i.name] AS interests
        """,
        id=uid,
    )
    return rows[0] if rows else None


def names_for(ids: set[str] | list[str]) -> dict[str, str]:
    """Dictionnaire id -> nom, en une seule requête (évite une requête par publication)."""
    if not ids:
        return {}
    rows = cypher("MATCH (u:User) WHERE u.id IN $ids RETURN u.id AS id, u.name AS name", ids=list(ids))
    return {r["id"]: r["name"] for r in rows}


# ---------- Abonnements ----------
def follow(a: str, b: str) -> None:
    cypher(
        """
        MATCH (a:User {id: $a}), (b:User {id: $b})
        MERGE (a)-[r:FOLLOWS]->(b)
        ON CREATE SET r.since = datetime()
        """,
        a=a, b=b,
    )


def unfollow(a: str, b: str) -> None:
    cypher("MATCH (:User {id: $a})-[r:FOLLOWS]->(:User {id: $b}) DELETE r", a=a, b=b)


def following(uid: str) -> list[dict]:
    return cypher(
        "MATCH (:User {id: $id})-[:FOLLOWS]->(f:User) RETURN f.id AS id, f.name AS name, f.city AS city ORDER BY f.name",
        id=uid,
    )


def followers(uid: str) -> list[dict]:
    return cypher(
        "MATCH (f:User)-[:FOLLOWS]->(:User {id: $id}) RETURN f.id AS id, f.name AS name, f.city AS city ORDER BY f.name",
        id=uid,
    )


# ---------- Recommandations ----------
def recommendations(uid: str, limit: int) -> list[dict]:
    """Comptes à suivre.

    Score = 2 points par ami en commun (quelqu'un que je suis et qui suit ce compte)
          + 1 point par intérêt en commun
          + 3 points si ce compte me suit déjà.
    Les comptes déjà suivis et moi-même sont exclus. Seuls les scores > 0 sont proposés.
    """
    return cypher(
        """
        MATCH (me:User {id: $id})
        MATCH (s:User)
        WHERE s <> me AND NOT (me)-[:FOLLOWS]->(s)
        OPTIONAL MATCH (me)-[:FOLLOWS]->(m:User)-[:FOLLOWS]->(s)
        WITH me, s, collect(DISTINCT {id: m.id, name: m.name}) AS raw_via
        OPTIONAL MATCH (me)-[:INTERESTED_IN]->(i:Interest)<-[:INTERESTED_IN]-(s)
        WITH me, s, [v IN raw_via WHERE v.id IS NOT NULL] AS via, collect(DISTINCT i.name) AS interests
        WITH s, via, interests, EXISTS { (s)-[:FOLLOWS]->(me) } AS follows_me
        WITH s, via, interests, follows_me,
             size(via) * 2 + size(interests) + CASE WHEN follows_me THEN 3 ELSE 0 END AS score
        WHERE score > 0
        RETURN s.id AS id, s.name AS name, s.city AS city, via, interests, follows_me, score
        ORDER BY score DESC, s.name
        LIMIT $limit
        """,
        id=uid, limit=limit,
    )


def shortest_path(a: str, b: str) -> dict:
    """Plus court chemin entre deux comptes (liens d'abonnement dans les deux sens, 6 sauts max)."""
    rows = cypher(
        """
        MATCH (x:User {id: $a}), (y:User {id: $b})
        MATCH p = shortestPath((x)-[:FOLLOWS*..6]-(y))
        RETURN [n IN nodes(p) | {id: n.id, name: n.name}] AS path, length(p) AS hops
        """,
        a=a, b=b,
    )
    return rows[0] if rows else {"path": [], "hops": None}


# ---------- Statistiques ----------
def count_users() -> int:
    return cypher("MATCH (u:User) RETURN count(u) AS n")[0]["n"]


def count_follows() -> int:
    return cypher("MATCH (:User)-[f:FOLLOWS]->(:User) RETURN count(f) AS n")[0]["n"]


def top_followed(limit: int = 5) -> list[dict]:
    return cypher(
        """
        MATCH (u:User)<-[:FOLLOWS]-(f:User)
        RETURN u.id AS id, u.name AS name, count(f) AS followers
        ORDER BY followers DESC, name LIMIT $limit
        """,
        limit=limit,
    )


def top_interests(limit: int = 5) -> list[dict]:
    return cypher(
        """
        MATCH (:User)-[r:INTERESTED_IN]->(i:Interest)
        RETURN i.name AS name, count(r) AS nb ORDER BY nb DESC, name LIMIT $limit
        """,
        limit=limit,
    )


# ---------- Maintenance (utilisée par les tests pour nettoyer ses comptes) ----------
def delete_users_by_prefix(prefix: str) -> None:
    cypher("MATCH (u:User) WHERE u.id STARTS WITH $p DETACH DELETE u", p=prefix)
    cypher("MATCH (i:Interest) WHERE i.name STARTS WITH 'zz_' AND NOT ()-[:INTERESTED_IN]->(i) DELETE i")
