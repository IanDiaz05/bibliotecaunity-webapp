"""Crea usuarios del panel admin. Único mecanismo de alta (no hay registro público).

Uso, desde la carpeta backend/:
    python -m app.cli --username admin --email admin@example.com

La contraseña se pide de forma interactiva (getpass) para que no quede en el
historial de la shell ni sea visible en la lista de procesos.
"""
import argparse
import asyncio
import getpass
import re
import sys

import aiosqlite

from app.core.config import settings
from app.core.security import BCRYPT_MAX_BYTES, hash_password
from app.db.database import init_db

MIN_PASSWORD_LEN = 8
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _fail(msg: str) -> None:
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def _ask_password() -> str:
    password = getpass.getpass("Contraseña: ")
    if len(password) < MIN_PASSWORD_LEN:
        _fail(f"la contraseña debe tener al menos {MIN_PASSWORD_LEN} caracteres.")
    if len(password.encode("utf-8")) > BCRYPT_MAX_BYTES:
        _fail(f"la contraseña no puede superar {BCRYPT_MAX_BYTES} bytes.")
    if getpass.getpass("Repite la contraseña: ") != password:
        _fail("las contraseñas no coinciden.")
    return password


async def create_user(username: str, email: str, password: str) -> int:
    await init_db()
    async with aiosqlite.connect(settings.DB_PATH) as db:
        async with db.execute(
            "SELECT username, email FROM usuarios WHERE username = ? OR email = ?",
            (username, email),
        ) as cursor:
            existing = await cursor.fetchone()
        if existing:
            campo = "username" if existing[0] == username else "email"
            _fail(f"ya existe un usuario con ese {campo}.")

        cursor = await db.execute(
            "INSERT INTO usuarios (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, hash_password(password)),
        )
        await db.commit()
        return cursor.lastrowid


def main() -> None:
    parser = argparse.ArgumentParser(description="Crear un usuario del panel admin.")
    parser.add_argument("--username", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    username = args.username.strip()
    email = args.email.strip().lower()
    if not USERNAME_RE.match(username):
        _fail("username inválido (3-50 caracteres: letras, números, _ . -).")
    if not EMAIL_RE.match(email):
        _fail("email inválido.")

    password = _ask_password()
    user_id = asyncio.run(create_user(username, email, password))
    print(f"Usuario '{username}' creado (id={user_id}).")


if __name__ == "__main__":
    main()
