def _require_text(value, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must not be empty")

    return value.strip()

class Person:
    def __init__(self, first_name: str, last_name: str):
        self._first_name = _require_text(first_name, "First name")
        self._last_name = _require_text(last_name, "Last name")

    @property
    def first_name(self):
        return self._first_name

    @property
    def last_name(self):
        return self._last_name

class Passenger(Person):
    def __init__(self, first_name: str, last_name: str, document_number: str):
        super().__init__(first_name, last_name)
        self._document_number = _require_text(document_number, "Document number")

    @property
    def document_number(self):
        return self._document_number

class Cashier(Person):
    def __init__(self, cashier_id: int | None, first_name: str, last_name: str, username: str):
        super().__init__(first_name, last_name)
        self._id = cashier_id
        self._username = _require_text(username, "Username")

    @property
    def id(self):
        return self._id

    @property
    def username(self):
        return self._username