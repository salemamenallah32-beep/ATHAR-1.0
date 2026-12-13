import os
import tempfile

import pytest

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["ATHAR_DATABASE_URL"] = f"sqlite:///{_tmp.name}"

from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session  # noqa: E402

from app.db import engine, reset_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import backdate, seed_base, seed_cases  # noqa: E402


@pytest.fixture()
def client():
    reset_db()
    with Session(engine) as s:
        seed_base(s)
    with TestClient(app) as c:
        seed_cases(c)
        with Session(engine) as s:
            backdate(s)
        yield c
