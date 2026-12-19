"""Statistiques : agrégations MongoDB et requêtes Neo4j."""
from fastapi import APIRouter

from .. import documents, graph

router = APIRouter(prefix="/stats", tags=["Statistiques"])


@router.get("/overview")
def overview():
    return {
        "users": graph.count_users(),
        "follows": graph.count_follows(),
        "posts": documents.count_posts(),
        "comments": documents.count_comments(),
    }


@router.get("/tags")
def top_tags():
    return documents.top_tags()


@router.get("/commenters")
def top_commenters():
    rows = documents.top_commenters()
    names = graph.names_for([r["user_id"] for r in rows])
    return [{**r, "name": names.get(r["user_id"], r["user_id"])} for r in rows]


@router.get("/influencers")
def influencers():
    return graph.top_followed()


@router.get("/interests")
def interests():
    return graph.top_interests()
