"""Fixtures des tests d'intégration.

Prérequis : MongoDB et Neo4j démarrés, fichier .env renseigné.
Les tests créent leurs propres comptes (identifiants "t_...") puis les suppriment :
ils n'ont pas besoin du seed et ne modifient pas les données de démonstration.
"""
import pytest
from fastapi.testclient import TestClient

from app import documents, graph
from app.main import app

PREFIX = "t_"


def purge():
    graph.delete_users_by_prefix(PREFIX)
    documents.delete_posts_by_author_prefix(PREFIX)


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:  # le "with" exécute le démarrage (création des index et contraintes)
        yield c


@pytest.fixture
def scenario(client):
    """Mini-réseau :  t_a -> t_b -> t_c   et   t_f -> t_a   (t_d, t_e hors de la chaîne).

    Intérêts : a {chess, jazz} · b {cook} · c {cook, jazz} · d {chess} · e {other} · f {}
    """
    purge()
    users = {
        "t_a": ("Alice Test", ["zz_chess", "zz_jazz"]),
        "t_b": ("Bruno Test", ["zz_cook"]),
        "t_c": ("Chloé Test", ["zz_cook", "zz_jazz"]),
        "t_d": ("David Test", ["zz_chess"]),
        "t_e": ("Emma Test", ["zz_other"]),
        "t_f": ("Farid Test", []),
    }
    for uid, (name, interests) in users.items():
        r = client.post("/users", json={"id": uid, "name": name, "city": "Testville", "interests": interests})
        assert r.status_code == 201, r.text
    for a, b in [("t_a", "t_b"), ("t_b", "t_c"), ("t_f", "t_a")]:
        assert client.post(f"/users/{a}/follow/{b}").status_code == 201
    yield
    purge()
