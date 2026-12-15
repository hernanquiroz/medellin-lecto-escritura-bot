"""Ejecuta una vez para crear leo.db."""
from db import init_db, get_user, update_user, log_interaction

if __name__ == "__main__":
    init_db()
    print("✅ Base de datos lista: leo.db")
