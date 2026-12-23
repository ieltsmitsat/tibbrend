"""FastAPI app: admin panel, admin API, Instagram webhook."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Response
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import admin, public, webapp
from app.core.config import settings
from app.db.seed import seed_demo
from app.db.session import SessionLocal, init_db

logger = logging.getLogger(__name__)
ADMIN_DIR = Path(__file__).resolve().parent.parent / "admin"
WEBAPP_DIR = Path(__file__).resolve().parent.parent / "webapp"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    await init_db()
    if not settings.is_production:
        async with SessionLocal() as session:
            await seed_demo(session)
    yield


class FreshStaticFiles(StaticFiles):
    """Pages are revalidated on every open; otherwise Telegram keeps showing an old Mini App after an update."""

    def file_response(self, *args: Any, **kwargs: Any) -> Response:
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)
app.include_router(public.router)
app.include_router(admin.router)
app.include_router(webapp.router)
app.mount("/admin", FreshStaticFiles(directory=ADMIN_DIR, html=True), name="admin")
app.mount("/app", FreshStaticFiles(directory=WEBAPP_DIR, html=True), name="webapp")


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse("/admin/")
