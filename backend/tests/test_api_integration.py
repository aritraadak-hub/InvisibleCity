"""Optional integration tests executed ONLY when TEST_DATABASE_URL is configured.

Never targets the main hosted production database unless explicitly opted in.
"""

import os
import pytest

from app.database.session import check_database_health

TEST_DB_URL = os.getenv("TEST_DATABASE_URL")


@pytest.mark.skipif(
    not TEST_DB_URL,
    reason="TEST_DATABASE_URL not set; skipping live PostGIS integration test.",
)
def test_live_postgis_available():
    os.environ["DATABASE_URL"] = TEST_DB_URL  # type: ignore[assignment]
    result = check_database_health()
    assert result["database_connected"] is True
    assert result["postgis_available"] is True
