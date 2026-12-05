import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://company:company@127.0.0.1:54329/companyos_test",
)
os.environ.setdefault("COMPANY_OS_DEV_MODE", "1")
os.environ.setdefault("COMPANY_OS_PROVIDER_MODE", "mock")
os.environ.setdefault("COMPANY_OS_WORKER", "0")
os.environ.setdefault("COMPANY_OS_OWNER_TOKEN", "test-owner-token")
os.environ.setdefault("COMPANY_OS_ALLOW_API_BILLING", "0")

import pytest

from company_os.config import reload_settings
from company_os.db import SessionLocal, engine, init_db
from company_os.models import Base
from company_os.providers import registry
from company_os.seed import seed

reload_settings()


@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    init_db()
    session = SessionLocal()
    seed(session)
    session.commit()
    registry.reset_mocks()
    yield session
    session.close()
