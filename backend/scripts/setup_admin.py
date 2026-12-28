"""Environment-variable-driven Administrator account setup script.

Usage (Windows PowerShell):
    $env:ADMIN_EMAIL = "admin@your-org.com"
    $env:ADMIN_PASSWORD = "ChooseAStrongPassword123!"
    $env:ADMIN_FULL_NAME = "Platform Administrator"
    .\.venv\Scripts\python.exe scripts\setup_admin.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password
from app.database.session import get_session_factory
from app.models.domain import Role, User
from app.services.audit_service import log_audit_event


def main() -> None:
    email = (os.getenv("ADMIN_EMAIL") or "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD") or ""
    full_name = (os.getenv("ADMIN_FULL_NAME") or "InvisibleCity Administrator").strip()
    org = (os.getenv("ADMIN_ORGANIZATION") or "InvisibleCity Urban Command").strip()

    if not email or "@" not in email:
        print("[ERROR] Set ADMIN_EMAIL environment variable to a valid email address.")
        sys.exit(1)
    if len(password) < 8:
        print("[ERROR] Set ADMIN_PASSWORD environment variable (minimum 8 characters).")
        sys.exit(1)

    db = get_session_factory()()
    try:
        admin_role = db.query(Role).filter(Role.name == "ADMIN").first()
        if not admin_role:
            print("[ERROR] ADMIN role not found. Run 'alembic upgrade head' first.")
            sys.exit(1)

        existing = db.query(User).filter(User.email == email).first()
        if existing:
            existing.hashed_password = hash_password(password)
            existing.role_id = admin_role.id
            existing.full_name = full_name
            existing.is_active = True
            action = "admin_account_updated"
        else:
            existing = User(
                email=email,
                full_name=full_name,
                hashed_password=hash_password(password),
                role_id=admin_role.id,
                organization=org,
                is_active=True,
            )
            db.add(existing)
            action = "admin_account_created"
        db.flush()
        log_audit_event(
            db,
            action=action,
            entity_type="user",
            entity_id=email,
            user=existing,
            details={"via": "setup_admin.py", "role": "ADMIN"},
        )
        db.commit()
        print(f"[OK] Administrator account ready: {email} (role=ADMIN)")
    finally:
        db.close()


if __name__ == "__main__":
    main()
