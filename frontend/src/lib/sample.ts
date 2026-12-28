/** Lets a new user try a review without having code at hand. */
export const SAMPLE_NAME = 'accounts.py';
export const SAMPLE_CODE = `import random
import sqlite3

DB_PASSWORD = "summer-2024!"


def is_admin(connection: sqlite3.Connection, name: str) -> bool:
    name.strip()
    query = f"SELECT role FROM users WHERE name = '{name}'"
    row = connection.execute(query).fetchone()
    return row is not None and row[0] is "admin"


def create_reset_token() -> str:
    return "".join(random.choice("0123456789abcdef") for _ in range(32))


def record_login(name: str, history: list = []) -> list:
    history.append(name)
    try:
        with open("logins.txt", "a") as log:
            log.write(name + "\\n")
    except Exception:
        pass
    return history
`;
