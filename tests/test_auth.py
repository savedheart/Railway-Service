import pytest

from app.auth import AuthService, hash_password, verify_password

@pytest.fixture
def auth_service(test_db):
    return AuthService(test_db)

def test_register_cashier_creates_record(auth_service):
    cashier = auth_service.register_cashier("Ірина", "Шевченко", "irina", "secret123")

    assert cashier.id is not None
    assert cashier.username == "irina"

def test_password_is_stored_as_hash(auth_service, test_db):
    auth_service.register_cashier("Ірина", "Шевченко", "irina", "secret123")

    from app.database import get_connection
    with get_connection(test_db) as connection:
        stored = connection.execute("SELECT password_hash FROM cashiers WHERE username = 'irina'").fetchone()[0]

    assert stored != "secret123"
    assert verify_password("secret123", stored)

def test_same_password_gives_different_hashes():
    assert hash_password("secret123") != hash_password("secret123")

def test_verify_password_rejects_wrong_password():
    stored = hash_password("secret123")

    assert verify_password("wrong", stored) is False

def test_verify_password_rejects_malformed_hash():
    assert verify_password("secret123", "not-a-valid-hash") is False

def test_register_rejects_duplicate_username(auth_service):
    auth_service.register_cashier("Ірина", "Шевченко", "irina", "secret123")

    with pytest.raises(ValueError, match="already exists"):
        auth_service.register_cashier("Олена", "Коваль", "irina", "other456")

def test_register_rejects_empty_password(auth_service):
    with pytest.raises(ValueError, match="Password"):
        auth_service.register_cashier("Ірина", "Шевченко", "irina", "")

def test_register_rejects_empty_name(auth_service):
    with pytest.raises(ValueError, match="First name"):
        auth_service.register_cashier("   ", "Шевченко", "irina", "secret123")

def test_login_with_correct_credentials_returns_token(auth_service):
    auth_service.register_cashier("Ірина", "Шевченко", "irina", "secret123")

    token = auth_service.login("irina", "secret123")

    assert isinstance(token, str)
    assert auth_service.get_cashier_id(token) is not None

def test_login_with_wrong_password_returns_none(auth_service):
    auth_service.register_cashier("Ірина", "Шевченко", "irina", "secret123")

    assert auth_service.login("irina", "wrong") is None

def test_login_with_unknown_user_returns_none(auth_service):
    assert auth_service.login("nobody", "secret123") is None

def test_unknown_token_has_no_cashier(auth_service):
    assert auth_service.get_cashier_id("invalid-token") is None

def test_logout_invalidates_token(auth_service):
    auth_service.register_cashier("Ірина", "Шевченко", "irina", "secret123")
    token = auth_service.login("irina", "secret123")

    auth_service.logout(token)

    assert auth_service.get_cashier_id(token) is None