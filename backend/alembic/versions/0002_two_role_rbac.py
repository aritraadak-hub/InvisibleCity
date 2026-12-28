"""Safe migration consolidating legacy roles into exactly two roles: ADMIN and USER.

Guarantees:
- Never deletes any existing user accounts.
- Never silently elevates ambiguous legacy roles (Engineer, Data Analyst) to ADMIN.
- Administrator -> ADMIN (unambiguous).
- Viewer -> USER (unambiguous).
- Engineer / Data Analyst -> USER (conservative fallback; recorded in audit_events
  and notifications so an ADMIN can explicitly approve any role elevation).

Revision ID: 0002_two_role_rbac
Revises: 0001_initial_schema
Create Date: 2026-12-28
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_two_role_rbac"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ADMIN_PERMS = sorted(
    [
        "dashboard:read",
        "assets:read",
        "assets:write",
        "assets:delete",
        "quality:read",
        "quality:scan",
        "quality:resolve",
        "excavation:read",
        "excavation:create",
        "priorities:read",
        "priorities:write",
        "priorities:configure",
        "imports:execute",
        "reports:read",
        "reports:generate",
        "sources:read",
        "sources:write",
        "notifications:read",
        "notifications:write",
        "audit:read",
        "admin:manage",
        "assistant:use",
    ]
)

USER_PERMS = sorted(
    [
        "dashboard:read",
        "assets:read",
        "quality:read",
        "excavation:read",
        "excavation:create",
        "priorities:read",
        "reports:read",
        "reports:generate",
        "sources:read",
        "notifications:read",
        "assistant:use",
    ]
)


def upgrade() -> None:
    conn = op.get_bind()
    now = datetime.now(timezone.utc)

    # 1. Ensure ADMIN and USER roles exist
    for role_name, desc, perms in [
        ("ADMIN", "Full platform administration, asset management, imports, quality resolution, and audit logs.", ADMIN_PERMS),
        ("USER", "Explore maps, 3D underground view, search assets, run excavation screening, and generate permitted reports.", USER_PERMS),
    ]:
        existing = conn.execute(
            sa.text("SELECT id FROM roles WHERE name = :name"),
            {"name": role_name},
        ).scalar()
        if existing is None:
            conn.execute(
                sa.text(
                    "INSERT INTO roles (name, description, permissions, created_at) "
                    "VALUES (:name, :desc, CAST(:perms AS json), :now)"
                ),
                {"name": role_name, "desc": desc, "perms": json.dumps(perms), "now": now},
            )
        else:
            conn.execute(
                sa.text(
                    "UPDATE roles SET description = :desc, permissions = CAST(:perms AS json) "
                    "WHERE id = :id"
                ),
                {"id": existing, "desc": desc, "perms": json.dumps(perms)},
            )

    admin_id = conn.execute(sa.text("SELECT id FROM roles WHERE name = 'ADMIN'")).scalar()
    user_id = conn.execute(sa.text("SELECT id FROM roles WHERE name = 'USER'")).scalar()

    # 2. Identify ambiguous legacy roles before remapping
    ambiguous_rows = conn.execute(
        sa.text(
            """
            SELECT u.email, r.name AS legacy_role
            FROM users u
            JOIN roles r ON r.id = u.role_id
            WHERE r.name NOT IN ('ADMIN', 'USER', 'Administrator', 'Viewer')
            """
        )
    ).mappings().all()

    # 3. Unambiguous mappings
    conn.execute(
        sa.text(
            """
            UPDATE users SET role_id = :admin_id
            WHERE role_id IN (SELECT id FROM roles WHERE name = 'Administrator')
            """
        ),
        {"admin_id": admin_id},
    )
    conn.execute(
        sa.text(
            """
            UPDATE users SET role_id = :user_id
            WHERE role_id IN (SELECT id FROM roles WHERE name NOT IN ('ADMIN', 'USER', 'Administrator'))
            """
        ),
        {"user_id": user_id},
    )

    # 4. Log ambiguous legacy mappings transparently for explicit ADMIN approval
    if ambiguous_rows:
        flagged = [{"email": r["email"], "legacy_role": r["legacy_role"], "assigned": "USER"} for r in ambiguous_rows]
        conn.execute(
            sa.text(
                """
                INSERT INTO audit_events (user_id, user_email, action, entity_type, entity_id, details, created_at)
                VALUES (NULL, 'migration', 'role_migration_review_required', 'roles', '0002_two_role_rbac', CAST(:details AS json), :now)
                """
            ),
            {"details": json.dumps({"ambiguous_accounts": flagged, "policy": "conservative_USER_no_silent_elevation"}), "now": now},
        )
        conn.execute(
            sa.text(
                """
                INSERT INTO notifications (user_id, title, message, category, severity, is_read, link_path, created_at)
                VALUES (NULL, :title, :msg, 'system', 'warning', FALSE, '/user-management', :now)
                """
            ),
            {
                "title": "Action Required: Review Migrated Account Roles",
                "msg": (
                    f"{len(flagged)} legacy account(s) ({', '.join(r['email'] for r in flagged)}) "
                    "were conservatively mapped to USER during the two-role migration. "
                    "Review in User Management to explicitly approve any ADMIN elevation."
                ),
                "now": now,
            },
        )

    # 5. Remove legacy roles now that no user references them
    conn.execute(sa.text("DELETE FROM roles WHERE name NOT IN ('ADMIN', 'USER')"))


def downgrade() -> None:
    # Non-destructive downgrade keeps ADMIN/USER rows intact to avoid data loss
    pass
