from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import get_sessionmaker
from app.routers import auth, connections, people, posts, users
from app.seed import seed_if_empty


def run_migrations() -> None:
    from alembic import command
    from alembic.config import Config

    backend_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "alembic"))
    command.upgrade(cfg, "head")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    run_migrations()
    if get_settings().app_env != "test":
        session = get_sessionmaker()()
        try:
            seed_if_empty(session)
        finally:
            session.close()
    yield


def create_app() -> FastAPI:
    get_settings()
    app = FastAPI(title="Cove", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5184", "http://127.0.0.1:5184"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth.router, prefix="/api")
    app.include_router(users.router, prefix="/api")
    app.include_router(posts.router, prefix="/api")
    app.include_router(connections.router, prefix="/api")
    app.include_router(people.router, prefix="/api")
    return app


app = create_app()
