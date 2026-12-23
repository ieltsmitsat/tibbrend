import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp}/test.db"
os.environ["BOT_TOKEN"] = ""
os.environ["COURIER_BOT_TOKEN"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["INSTAGRAM_ACCESS_TOKEN"] = ""
os.environ["INSTAGRAM_APP_SECRET"] = "test_secret"
os.environ["DEBOUNCE_SECONDS"] = "0.05"
# never reach real services with keys from a developer's .env
os.environ["TOLOVAPI_SHOP_ID"] = ""
os.environ["TOLOVAPI_KEY"] = ""
os.environ["WEBAPP_URL"] = ""
os.environ["ADMIN_GROUP_ID"] = ""
os.environ["ENVIRONMENT"] = "test"

import pytest  # noqa: E402
from sqlalchemy import delete  # noqa: E402

from app.db import models  # noqa: E402
from app.db.seed import seed_demo  # noqa: E402
from app.db.session import SessionLocal, engine, init_db  # noqa: E402


@pytest.fixture(autouse=True)
async def db():
    await init_db()
    async with SessionLocal() as s:
        for table in reversed(models.Base.metadata.sorted_tables):
            await s.execute(delete(table))
        await s.commit()
        await seed_demo(s)
    yield
    await engine.dispose()


@pytest.fixture
async def session():
    async with SessionLocal() as s:
        yield s
