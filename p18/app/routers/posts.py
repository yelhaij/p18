"""Publications, commentaires et likes (MongoDB). L'existence des comptes est vérifiée dans Neo4j."""
from fastapi import APIRouter, HTTPException

from .. import documents, graph
from ..schemas import CommentIn, LikeIn, PostIn
from .users import require_user

router = APIRouter(tags=["Publications"])


def object_id_or_400(pid: str):
    oid = documents.to_object_id(pid)
    if oid is None:
        raise HTTPException(400, "Identifiant de publication invalide")
    return oid


@router.post("/posts", status_code=201)
def create_post(post: PostIn):
    require_user(post.author_id)
    return {"id": documents.create_post(post.author_id, post.content, post.tags)}


@router.post("/posts/{pid}/comments", status_code=201)
def add_comment(pid: str, comment: CommentIn):
    oid = object_id_or_400(pid)
    require_user(comment.user_id)
    if not documents.add_comment(oid, comment.user_id, comment.text.strip()):
        raise HTTPException(404, "Publication introuvable")
    return {"ok": True}


@router.post("/posts/{pid}/like")
def toggle_like(pid: str, body: LikeIn):
    oid = object_id_or_400(pid)
    require_user(body.user_id)
    result = documents.toggle_like(oid, body.user_id)
    if result is None:
        raise HTTPException(404, "Publication introuvable")
    return result


@router.delete("/posts/{pid}")
def delete_post(pid: str):
    if not documents.delete_post(object_id_or_400(pid)):
        raise HTTPException(404, "Publication introuvable")
    return {"ok": True}
