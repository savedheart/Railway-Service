import pytest

from app.database import init_db, seed_db
from app.search_service import SearchService

@pytest.fixture
def test_db(tmp_path):
    db_path = tmp_path / "test_railway.db"

    init_db(db_path)
    seed_db(db_path)

    return db_path

@pytest.fixture
def search_service(test_db):
    return SearchService(test_db)