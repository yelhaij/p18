"""Validation des données entrantes (Pydantic). Les entrées invalides renvoient une erreur 422."""
from pydantic import BaseModel, Field, field_validator

ID_PATTERN = r"^[A-Za-z0-9_-]{1,40}$"


def _clean_words(values: list[str]) -> list[str]:
    """Minuscules, sans espaces superflus, sans doublons, en gardant l'ordre."""
    seen: dict[str, None] = {}
    for v in values:
        v = v.strip().lower().lstrip("#")
        if v:
            seen[v] = None
    return list(seen)


class UserIn(BaseModel):
    id: str | None = Field(default=None, pattern=ID_PATTERN, examples=["u51"])
    name: str = Field(min_length=2, max_length=60)
    city: str = Field(min_length=2, max_length=60)
    interests: list[str] = Field(default_factory=list, max_length=10)

    _norm_interests = field_validator("interests")(_clean_words)


class PostIn(BaseModel):
    author_id: str = Field(pattern=ID_PATTERN)
    content: str = Field(min_length=1, max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=10)

    _norm_tags = field_validator("tags")(_clean_words)

    @field_validator("content")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le texte ne peut pas être vide")
        return v


class CommentIn(BaseModel):
    user_id: str = Field(pattern=ID_PATTERN)
    text: str = Field(min_length=1, max_length=300)


class LikeIn(BaseModel):
    user_id: str = Field(pattern=ID_PATTERN)
