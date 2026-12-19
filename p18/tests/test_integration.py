"""Tests d'intégration : API -> MongoDB + Neo4j réels.  Lancer :  python -m pytest -v"""
import pytest

UNKNOWN_POST = "0" * 24  # identifiant MongoDB valide mais inexistant


def new_post(client, author, content="Bonjour", tags=None):
    r = client.post("/posts", json={"author_id": author, "content": content, "tags": tags or []})
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ---------- Technique ----------
def test_health_les_deux_bases_repondent(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"mongodb": "ok", "neo4j": "ok"}


# ---------- Comptes ----------
def test_creation_compte_normalise_les_interets(client, scenario):
    r = client.post("/users", json={"id": "t_new", "name": "Nina Test", "city": "Rabat",
                                    "interests": [" ZZ_Art ", "zz_art", "#zz_film"]})
    assert r.status_code == 201
    profile = client.get("/users/t_new").json()
    assert sorted(profile["interests"]) == ["zz_art", "zz_film"]
    assert profile["followers"] == 0 and profile["following"] == 0


def test_creation_sans_identifiant_en_genere_un(client):
    r = client.post("/users", json={"name": "Sans Id", "city": "Fès"})
    assert r.status_code == 201
    uid = r.json()["id"]
    try:
        assert client.get(f"/users/{uid}").status_code == 200
    finally:
        from app import graph
        graph.delete_users_by_prefix(uid)


def test_identifiant_en_double_refuse(client, scenario):
    r = client.post("/users", json={"id": "t_a", "name": "Autre Nom", "city": "Fès"})
    assert r.status_code == 409


@pytest.mark.parametrize("payload", [
    {"id": "id invalide!", "name": "Nom Valide", "city": "Rabat"},
    {"id": "t_x", "name": "A", "city": "Rabat"},
    {"id": "t_x", "name": "Nom Valide", "city": ""},
])
def test_validation_compte_refuse_les_donnees_invalides(client, payload):
    assert client.post("/users", json=payload).status_code == 422


def test_compte_inconnu_donne_404(client):
    for url in ("/users/t_nope", "/feed/t_nope", "/recommendations/t_nope", "/users/t_nope/following"):
        assert client.get(url).status_code == 404, url


# ---------- Abonnements ----------
def test_regles_d_abonnement(client, scenario):
    assert client.post("/users/t_a/follow/t_a").status_code == 400
    assert client.post("/users/t_a/follow/t_nope").status_code == 404
    client.post("/users/t_a/follow/t_b")  # déjà suivi : pas de doublon
    assert client.get("/users/t_a").json()["following"] == 1
    assert [u["id"] for u in client.get("/users/t_b/followers").json()] == ["t_a"]


def test_desabonnement(client, scenario):
    assert client.delete("/users/t_a/follow/t_b").status_code == 200
    assert client.get("/users/t_a/following").json() == []


# ---------- Publications et fil d'actualité (MongoDB + Neo4j) ----------
def test_le_fil_contient_les_publications_des_comptes_suivis(client, scenario):
    pid = new_post(client, "t_b", "Message de Bruno", ["zz_tag"])
    feed_a = client.get("/feed/t_a").json()
    mine = [p for p in feed_a if p["id"] == pid]
    assert len(mine) == 1
    assert mine[0]["author_name"] == "Bruno Test"  # le nom vient de Neo4j, le texte de MongoDB
    assert mine[0]["tags"] == ["zz_tag"]
    # t_c ne suit pas t_b : il ne voit pas ce message
    assert pid not in [p["id"] for p in client.get("/feed/t_c").json()]


def test_le_fil_inclut_mes_propres_publications(client, scenario):
    pid = new_post(client, "t_e", "Mon message")
    assert pid in [p["id"] for p in client.get("/feed/t_e").json()]


def test_fil_trie_du_plus_recent_et_pagine(client, scenario):
    ids = [new_post(client, "t_b", f"Message {i}") for i in range(3)]
    page1 = [p["id"] for p in client.get("/feed/t_a", params={"limit": 2}).json()]
    page2 = [p["id"] for p in client.get("/feed/t_a", params={"limit": 2, "skip": 2}).json()]
    assert page1 == [ids[2], ids[1]]
    assert page2[0] == ids[0]
    dates = [p["created_at"] for p in client.get("/feed/t_a").json()]
    assert dates == sorted(dates, reverse=True)


def test_parametres_de_pagination_invalides(client, scenario):
    assert client.get("/feed/t_a", params={"limit": 0}).status_code == 422
    assert client.get("/feed/t_a", params={"skip": -1}).status_code == 422


def test_publication_vide_ou_auteur_inconnu_refuses(client, scenario):
    assert client.post("/posts", json={"author_id": "t_a", "content": "", "tags": []}).status_code == 422
    assert client.post("/posts", json={"author_id": "t_a", "content": "   ", "tags": []}).status_code == 422
    assert client.post("/posts", json={"author_id": "t_nope", "content": "x", "tags": []}).status_code == 404


def test_commentaire_affiche_le_nom_du_commentateur(client, scenario):
    pid = new_post(client, "t_b")
    assert client.post(f"/posts/{pid}/comments", json={"user_id": "t_a", "text": "Bravo"}).status_code == 201
    post = next(p for p in client.get("/feed/t_a").json() if p["id"] == pid)
    assert post["comments"][0]["text"] == "Bravo"
    assert post["comments"][0]["user_name"] == "Alice Test"


def test_erreurs_sur_commentaires(client, scenario):
    pid = new_post(client, "t_b")
    assert client.post("/posts/pas-un-id/comments", json={"user_id": "t_a", "text": "x"}).status_code == 400
    assert client.post(f"/posts/{UNKNOWN_POST}/comments", json={"user_id": "t_a", "text": "x"}).status_code == 404
    assert client.post(f"/posts/{pid}/comments", json={"user_id": "t_nope", "text": "x"}).status_code == 404


def test_like_est_une_bascule_sans_doublon(client, scenario):
    pid = new_post(client, "t_b")
    assert client.post(f"/posts/{pid}/like", json={"user_id": "t_a"}).json() == {"liked": True, "likes": 1}
    assert client.post(f"/posts/{pid}/like", json={"user_id": "t_c"}).json() == {"liked": True, "likes": 2}
    assert client.post(f"/posts/{pid}/like", json={"user_id": "t_a"}).json() == {"liked": False, "likes": 1}
    assert client.post(f"/posts/{UNKNOWN_POST}/like", json={"user_id": "t_a"}).status_code == 404


def test_suppression_de_publication(client, scenario):
    pid = new_post(client, "t_b")
    assert client.delete(f"/posts/{pid}").status_code == 200
    assert client.delete(f"/posts/{pid}").status_code == 404
    assert client.delete("/posts/pas-un-id").status_code == 400


# ---------- Recommandations (Neo4j) ----------
def test_scores_de_recommandation(client, scenario):
    recs = {r["id"]: r for r in client.get("/recommendations/t_a", params={"limit": 20}).json()}
    # t_c : 1 ami en commun (t_b) x 2 + 1 intérêt commun (jazz)
    assert recs["t_c"]["score"] == 3
    assert [v["id"] for v in recs["t_c"]["via"]] == ["t_b"]
    assert recs["t_c"]["interests"] == ["zz_jazz"]
    # t_d : 1 intérêt commun (échecs), aucun ami en commun
    assert recs["t_d"]["score"] == 1 and recs["t_d"]["via"] == []
    # t_f me suit déjà : +3
    assert recs["t_f"]["score"] == 3 and recs["t_f"]["follows_me"] is True


def test_recommandations_excluent_soi_les_suivis_et_les_scores_nuls(client, scenario):
    recs = client.get("/recommendations/t_a", params={"limit": 20}).json()
    ids = {r["id"] for r in recs}
    assert "t_a" not in ids          # moi-même
    assert "t_b" not in ids          # déjà suivi
    assert "t_e" not in ids          # aucun lien ni intérêt commun
    assert all(r["score"] > 0 for r in recs)
    scores = [r["score"] for r in recs]
    assert scores == sorted(scores, reverse=True)


def test_recommandation_disparait_apres_abonnement(client, scenario):
    client.post("/users/t_a/follow/t_c")
    assert "t_c" not in {r["id"] for r in client.get("/recommendations/t_a", params={"limit": 20}).json()}


def test_limite_de_recommandations(client, scenario):
    assert len(client.get("/recommendations/t_a", params={"limit": 1}).json()) == 1
    assert client.get("/recommendations/t_a", params={"limit": 0}).status_code == 422


# ---------- Chemin le plus court (Neo4j) ----------
def test_plus_court_chemin(client, scenario):
    r = client.get("/path/t_a/t_c").json()
    assert r["hops"] == 2
    assert [n["name"] for n in r["path"]] == ["Alice Test", "Bruno Test", "Chloé Test"]
    assert client.get("/path/t_a/t_a").json()["hops"] == 0
    assert client.get("/path/t_a/t_e").json() == {"path": [], "hops": None}
    assert client.get("/path/t_a/t_nope").status_code == 404


# ---------- Statistiques ----------
def test_statistiques(client, scenario):
    before = client.get("/stats/overview").json()
    pid = new_post(client, "t_b", tags=["zz_tag"])
    client.post(f"/posts/{pid}/comments", json={"user_id": "t_a", "text": "ok"})
    after = client.get("/stats/overview").json()
    assert after["posts"] == before["posts"] + 1
    assert after["comments"] == before["comments"] + 1
    assert set(after) == {"users", "follows", "posts", "comments"}
    for url in ("/stats/tags", "/stats/commenters", "/stats/influencers", "/stats/interests"):
        assert client.get(url).status_code == 200, url


# ---------- Résultats attendus par le sujet (nécessite : python scripts/seed.py) ----------
def test_jeu_de_donnees_du_sujet(client):
    stats = client.get("/stats/overview").json()
    if stats["users"] < 50:
        pytest.skip("Données de démonstration absentes : lancer python scripts/seed.py")
    assert stats["users"] >= 50
    assert stats["posts"] >= 200
    assert stats["follows"] >= 100
    assert isinstance(client.get("/feed/u1").json(), list)
    assert len(client.get("/recommendations/u1").json()) > 0
