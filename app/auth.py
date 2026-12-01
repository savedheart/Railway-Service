import hashlib
import hmac
import secrets
import sqlite3
import sys

from app.database import DB_PATH, get_connection, init_db
from app.persons import Cashier

PBKDF2_ITERATIONS = 100_000

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ITERATIONS).hex()

    return f"{salt}${digest}"

def verify_password(password: str, stored_hash: str) -> bool:
    salt, _, expected = stored_hash.partition("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ITERATIONS).hex()

    return hmac.compare_digest(digest, expected)

class AuthService:
    def __init__(self, db_path=DB_PATH):
        self._db_path = db_path
        self._sessions = {}

    def register_cashier(self, first_name: str, last_name: str, username: str, password: str) -> Cashier:
        if not isinstance(password, str) or not password:
            raise ValueError("Password must not be empty")

        cashier = Cashier(None, first_name, last_name, username)

        try:
            with get_connection(self._db_path) as connection:
                cursor = connection.execute(
                    "INSERT INTO cashiers (first_name, last_name, username, password_hash) VALUES (?, ?, ?, ?)",
                    (cashier.first_name, cashier.last_name, cashier.username, hash_password(password)),
                )
                cashier_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("Username already exists")

        return Cashier(cashier_id, cashier.first_name, cashier.last_name, cashier.username)

    def login(self, username: str, password: str) -> str | None:
        with get_connection(self._db_path) as connection:
            row = connection.execute(
                "SELECT id, password_hash FROM cashiers WHERE username = ?",
                (username.strip(),),
            ).fetchone()

        if row is None or not verify_password(password, row["password_hash"]):
            return None

        token = secrets.token_urlsafe(32)
        self._sessions[token] = row["id"]

        return token

    def get_cashier_id(self, token: str) -> int | None:
        return self._sessions.get(token)

    def logout(self, token: str) -> None:
        self._sessions.pop(token, None)

if __name__ == "__main__":
    # Створення касира вручну: python -m app.auth Імʼя Прізвище логін пароль
    if len(sys.argv) != 5:
        print("Usage: python -m app.auth FIRST_NAME LAST_NAME USERNAME PASSWORD")
        sys.exit(1)

    init_db()
    cashier = AuthService().register_cashier(*sys.argv[1:5])
    print(f"Cashier created: id={cashier.id}, username={cashier.username}")