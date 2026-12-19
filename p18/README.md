# P18 — Réseau social avec recommandations relationnelles

Application web : **React → API REST FastAPI → MongoDB (publications, commentaires) + Neo4j (comptes, abonnements, intérêts)**.
Aucune autre technologie : pas de Docker, pas de Node.js à installer (React est fourni dans `static/vendor`).

## Architecture

```
Navigateur (React, HTML, CSS)
        │  fetch / JSON
        ▼
FastAPI  (app/main.py + app/routers/*)
        │
        ├── app/documents.py ──▶ MongoDB : collection « posts »
        └── app/graph.py     ──▶ Neo4j   : graphe User / Interest
```

Le fil d'actualité croise les deux bases : Neo4j dit *qui je suis*, MongoDB renvoie *leurs publications*.

## Modèles de données

**MongoDB — collection `posts`** (commentaires imbriqués : on les lit toujours avec leur publication)
```json
{
  "_id": "ObjectId",
  "author_id": "u12",
  "content": "Tajine de poulet aux olives réussi du premier coup.",
  "tags": ["cuisine", "maroc"],
  "created_at": "2026-11-20T18:04:00Z",
  "likes": 3,
  "liked_by": ["u3", "u8", "u21"],
  "comments": [{ "user_id": "u5", "text": "Super idée !", "date": "2026-11-20T19:10:00Z" }]
}
```
Index : `(author_id, created_at ↓)` pour le fil, `created_at ↓`, `tags` pour les statistiques.

**Neo4j — graphe**
```
(:User {id, name, city}) -[:FOLLOWS {since}]-> (:User)
(:User)                  -[:INTERESTED_IN]->   (:Interest {name})
```
Contraintes d'unicité sur `User.id` et `Interest.name`.

## Moteur de recommandation (Cypher, `app/graph.py`)

Pour un compte *moi*, chaque compte non suivi reçoit un score :

| Critère | Points |
|---|---|
| Ami en commun (quelqu'un que je suis et qui suit ce compte) | +2 par ami |
| Intérêt en commun | +1 par intérêt |
| Ce compte me suit déjà | +3 |

Seuls les scores > 0 sont proposés, triés par score décroissant. L'API renvoie aussi *pourquoi* (amis en commun, intérêts), affiché dans l'interface.

## Installation (Windows, sans Docker)

1. **MongoDB Community** installé comme service (`mongodb://localhost:27017`).
2. **Neo4j Desktop** : une instance démarrée (état *Running*), utilisateur `neo4j`.
3. Python 3.10 ou plus récent.

Dans un terminal, depuis ce dossier :

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env      # puis renseigner NEO4J_PASSWORD dans .env
python scripts/seed.py      # 50 comptes, 200 publications, 140 relations
python run.py               # http://localhost:8000
```

Pages utiles : `http://localhost:8000` (application), `/docs` (documentation interactive de l'API), `/health` (état des deux bases).

## Tests d'intégration

Les tests appellent l'API avec les vraies bases. Ils créent leurs propres comptes (`t_...`) et les suppriment : le seed n'est pas nécessaire et les données de démonstration restent intactes.

```powershell
python -m pytest -v
```

Ils couvrent : validation des entrées, abonnements, fil croisé MongoDB + Neo4j, pagination, commentaires, likes, calcul exact des scores de recommandation, plus court chemin, statistiques. Un dernier test vérifie les résultats attendus du sujet (≥ 50 comptes, ≥ 200 publications, ≥ 100 relations) et s'ignore si le seed n'a pas été lancé.

## API

| Méthode | Route | Base | Rôle |
|---|---|---|---|
| POST | `/users` | Neo4j | Créer un compte (identifiant généré si absent) |
| GET | `/users`, `/users/{id}` | Neo4j | Liste, profil (abonnés, abonnements, intérêts) |
| GET | `/users/{id}/following`, `/followers` | Neo4j | Abonnements, abonnés |
| POST / DELETE | `/users/{id}/follow/{cible}` | Neo4j | Suivre, ne plus suivre |
| POST | `/posts` | Mongo | Publier |
| POST | `/posts/{id}/comments` | Mongo | Commenter |
| POST | `/posts/{id}/like` | Mongo | Aimer / retirer son like |
| DELETE | `/posts/{id}` | Mongo | Supprimer |
| GET | `/feed/{id}?skip=&limit=` | Mongo + Neo4j | Fil d'actualité paginé |
| GET | `/recommendations/{id}?limit=` | Neo4j | Comptes à suivre |
| GET | `/path/{a}/{b}` | Neo4j | Plus court chemin entre deux comptes |
| GET | `/stats/overview`, `tags`, `commenters`, `influencers`, `interests` | Mongo / Neo4j | Statistiques |
| GET | `/health` | les deux | État des connexions |

## Structure

```
app/            config, connexions, couches Neo4j (graph.py) et MongoDB (documents.py), routeurs
scripts/seed.py données fictives reproductibles (graine fixe)
static/         index.html, style.css, app.jsx (React), vendor/ (React, Babel), fonts/
tests/          tests d'intégration
run.py          lancement du serveur
```

## Dépannage

- **`uvicorn.exe` bloqué par Windows** : utiliser `python run.py` (ou `python -m uvicorn app.main:app --reload`) et `python -m pytest`.
- **`/health` affiche une erreur `neo4j`** : l'instance n'est pas *Running*, ou `NEO4J_PASSWORD` du fichier `.env` est incorrect.
- **`/health` affiche une erreur `mongodb`** : le service MongoDB n'est pas démarré (`services.msc`).
- **Liste de comptes vide** : lancer `python scripts/seed.py`.
