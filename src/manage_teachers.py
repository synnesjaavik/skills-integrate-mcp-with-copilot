"""Create or update a teacher's password hash in the local credentials file."""

import getpass
import json
import os
import sys
import tempfile

from app import CREDENTIALS_FILE, password_hash


def main():
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        raise SystemExit("Usage: python src/manage_teachers.py USERNAME")

    password = getpass.getpass("Teacher password: ")
    if not password or password != getpass.getpass("Confirm password: "):
        raise SystemExit("Passwords must be non-empty and match.")

    if CREDENTIALS_FILE.exists():
        with CREDENTIALS_FILE.open(encoding="utf-8") as file:
            teachers = json.load(file)
        if not isinstance(teachers, dict) or not all(
            isinstance(username, str) and isinstance(hash_value, str)
            for username, hash_value in teachers.items()
        ):
            raise SystemExit("Credentials file must contain a JSON object of password hashes.")
    else:
        teachers = {}

    teachers[sys.argv[1]] = password_hash.hash(password)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=CREDENTIALS_FILE.parent, delete=False
        ) as file:
            temporary_path = file.name
            json.dump(teachers, file, indent=2)
            file.write("\n")
        os.replace(temporary_path, CREDENTIALS_FILE)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
    print(f"Teacher credentials saved to {CREDENTIALS_FILE}")


if __name__ == "__main__":
    main()
