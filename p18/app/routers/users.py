"""Comptes et abonnements (Neo4j)."""
from uuid import uuid4

from fastapi import APIRouter, HTTPException

from .. import graph
from ..schemas import UserIn

router = APIRouter(tags=["Utilisateurs"])


def require_user(uid: str) -> None:
    if not graph.user_exists(uid):
        raise HTTPException(404, "Utilisateur introuvable")


@router.post("/users", status_code=201)
def create_user(user: UserIn):
    uid = user.id or f"u_{uuid4().hex[:8]}"
    if graph.user_exists(uid):
        raise HTTPException(409, "Cet identifiant existe déjà")
    graph.create_user(uid, user.name.strip(), user.city.strip(), user.interests)
    return {"id": uid}


@router.get("/users")
def list_users():
    return graph.list_users()


@router.get("/users/{uid}")
def get_user(uid: str):
    profile = graph.get_profile(uid)
    if profile is None:
        raise HTTPException(404, "Utilisateur introuvable")
    return profile


@router.get("/users/{uid}/following")
def following(uid: str):
    require_user(uid)
    return graph.following(uid)


@router.get("/users/{uid}/followers")
def followers(uid: str):
    require_user(uid)
    return graph.followers(uid)


@router.post("/users/{uid}/follow/{target}", status_code=201)
def follow(uid: str, target: str):
    if uid == target:
        raise HTTPException(400, "Impossible de se suivre soi-même")
    require_user(uid)
    require_user(target)
    graph.follow(uid, target)
    return {"ok": True}


@router.delete("/users/{uid}/follow/{target}")
def unfollow(uid: str, target: str):
    graph.unfollow(uid, target)
    return {"ok": True}
