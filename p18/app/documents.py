"""MongoDB : publications et commentaires (une collection `posts`, commentaires imbriqués).

Document type :
    {
      _id, author_id, content, tags: [str], created_at,
      likes: int, liked_by: [user_id],
      comments: [{user_id, text, date}]
    }
Les commentaires sont imbriqués car on les lit toujours avec leur publication et qu'ils restent peu nombreux.
"""
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId

from .db import posts


def to_object_id(pid: str) -> ObjectId | None:
    try:
        return ObjectId(pid)
    except (InvalidId, TypeError):
        return None


def iso(dt: datetime) -> str:
    """MongoDB renvoie des dates UTC sans fuseau : on le précise pour que le navigateur affiche la bonne heure."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def serialize(doc: dict, names: dict[str, str]) -> dict:
    """Document MongoDB -> JSON, avec le nom des auteurs (qui vient de Neo4j)."""
    raw_likes = doc.get("likes", 0)
    if isinstance(raw_likes, list):
        liked_by = raw_likes
        likes_count = len(raw_likes)
    else:
        liked_by = doc.get("liked_by", [])
        likes_count = raw_likes

    comments = []
    for c in doc.get("comments", []):
        uid = c.get("user_id") or c.get("author_id", "")
        dt = c.get("date") or c.get("created_at")
        comments.append({
            "user_id": uid,
            "user_name": names.get(uid, uid),
            "text": c["text"],
            "date": iso(dt) if dt is not None else "",
        })

    return {
        "id": str(doc["_id"]),
        "author_id": doc["author_id"],
        "author_name": names.get(doc["author_id"], doc["author_id"]),
        "content": doc["content"],
        "tags": doc.get("tags", []),
        "created_at": iso(doc["created_at"]),
        "likes": likes_count,
        "liked_by": liked_by,
        "comments": comments,
    }


def author_and_commenter_ids(docs: list[dict]) -> set[str]:
    ids = {d["author_id"] for d in docs}
    for d in docs:
        for c in d.get("comments", []):
            uid = c.get("user_id") or c.get("author_id")
            if uid:
                ids.add(uid)
    return ids


def create_post(author_id: str, content: str, tags: list[str]) -> str:
    doc = {
        "author_id": author_id,
        "content": content,
        "tags": tags,
        "created_at": datetime.now(timezone.utc),
        "likes": 0,
        "liked_by": [],
        "comments": [],
    }
    return str(posts.insert_one(doc).inserted_id)


def feed(author_ids: list[str], skip: int, limit: int) -> list[dict]:
    cursor = (
        posts.find({"author_id": {"$in": author_ids}})
        .sort([("created_at", -1), ("_id", -1)])
        .skip(skip)
        .limit(limit)
    )
    return list(cursor)


def add_comment(oid: ObjectId, user_id: str, text: str) -> bool:
    res = posts.update_one(
        {"_id": oid},
        {"$push": {"comments": {"user_id": user_id, "text": text, "date": datetime.now(timezone.utc)}}},
    )
    return res.matched_count == 1


def toggle_like(oid: ObjectId, user_id: str) -> dict | None:
    """Ajoute le like, ou le retire s'il existe déjà. Renvoie None si la publication n'existe pas."""
    existing = posts.find_one({"_id": oid}, {"likes": 1})
    if existing is None:
        return None
    if isinstance(existing.get("likes"), list):
        liked_by = list(dict.fromkeys(existing["likes"]))
        posts.update_one({"_id": oid}, {"$set": {"liked_by": liked_by, "likes": len(liked_by)}})
    added = posts.update_one(
        {"_id": oid, "liked_by": {"$ne": user_id}},
        {"$addToSet": {"liked_by": user_id}, "$inc": {"likes": 1}},
    )
    if added.modified_count == 1:
        liked = True
    else:
        removed = posts.update_one(
            {"_id": oid, "liked_by": user_id},
            {"$pull": {"liked_by": user_id}, "$inc": {"likes": -1}},
        )
        if removed.modified_count == 0:
            return None
        liked = False
    doc = posts.find_one({"_id": oid}, {"likes": 1})
    return {"liked": liked, "likes": doc["likes"]}


def delete_post(oid: ObjectId) -> bool:
    return posts.delete_one({"_id": oid}).deleted_count == 1


# ---------- Statistiques (pipelines d'agrégation) ----------
def count_posts() -> int:
    return posts.count_documents({})


def count_comments() -> int:
    rows = list(posts.aggregate([{"$group": {"_id": None, "n": {"$sum": {"$size": "$comments"}}}}]))
    return rows[0]["n"] if rows else 0


def top_tags(limit: int = 5) -> list[dict]:
    return [
        {"tag": r["_id"], "nb": r["nb"]}
        for r in posts.aggregate([
            {"$unwind": "$tags"},
            {"$group": {"_id": "$tags", "nb": {"$sum": 1}}},
            {"$sort": {"nb": -1, "_id": 1}},
            {"$limit": limit},
        ])
    ]


def top_commenters(limit: int = 5) -> list[dict]:
    return [
        {"user_id": r["_id"], "nb": r["nb"]}
        for r in posts.aggregate([
            {"$unwind": "$comments"},
            {"$group": {"_id": {"$ifNull": ["$comments.user_id", "$comments.author_id"]}, "nb": {"$sum": 1}}},
            {"$match": {"_id": {"$ne": None}}},
            {"$sort": {"nb": -1, "_id": 1}},
            {"$limit": limit},
        ])
    ]


# ---------- Maintenance (utilisée par les tests) ----------
def delete_posts_by_author_prefix(prefix: str) -> None:
    posts.delete_many({"author_id": {"$regex": f"^{prefix}"}})
