"""Fonctionnalités qui croisent les deux bases : fil d'actualité, recommandations, chemin."""
from fastapi import APIRouter, HTTPException, Query

from .. import documents, graph
from .users import require_user

router = APIRouter(tags=["Réseau social"])


@router.get("/feed/{uid}")
def feed(uid: str, skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=50)):
    """Neo4j dit qui je suis -> MongoDB renvoie leurs publications (les miennes comprises)."""
    require_user(uid)
    author_ids = [u["id"] for u in graph.following(uid)] + [uid]
    docs = documents.feed(author_ids, skip, limit)
    names = graph.names_for(documents.author_and_commenter_ids(docs))
    return [documents.serialize(d, names) for d in docs]


@router.get("/recommendations/{uid}")
def recommendations(uid: str, limit: int = Query(5, ge=1, le=20)):
    require_user(uid)
    return graph.recommendations(uid, limit)


@router.get("/path/{a}/{b}")
def shortest_path(a: str, b: str):
    require_user(a)
    require_user(b)
    if a == b:
        name = graph.names_for([a])[a]
        return {"path": [{"id": a, "name": name}], "hops": 0}
    return graph.shortest_path(a, b)
