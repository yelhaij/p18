"""API REST : FastAPI -> MongoDB (publications) + Neo4j (utilisateurs, relations)."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from neo4j.exceptions import DriverError, Neo4jError
from pymongo.errors import PyMongoError

from . import config, db
from .routers import posts, social, stats, users

log = logging.getLogger("p18")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        db.init_schema()
    except Exception as exc:  # noqa: BLE001 - le serveur démarre quand même, /health explique le problème
        log.warning("Initialisation des bases impossible : %s", exc)
    yield
    db.neo4j_driver.close()
    db.mongo_client.close()


app = FastAPI(
    title="Réseau social P18",
    description="Contenus dans MongoDB, relations et recommandations dans Neo4j.",
    version="1.0.0",
    lifespan=lifespan,
)

for module in (users, posts, social, stats):
    app.include_router(module.router)


@app.exception_handler(Neo4jError)
@app.exception_handler(DriverError)
@app.exception_handler(PyMongoError)
async def database_error(request: Request, exc: Exception):
    return JSONResponse(
        status_code=503,
        content={"detail": f"Base de données indisponible ({type(exc).__name__}). Ouvrez /health pour le détail."},
    )


@app.get("/health", tags=["Technique"])
def health():
    status = db.check_connections()
    ok = all(v == "ok" for v in status.values())
    return JSONResponse(status_code=200 if ok else 503, content=status)


app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(config.STATIC_DIR / "index.html")
