"""Shared test configuration.

The in-memory SQLite URL is an explicit, isolated test dependency. It is never
used by development or production configuration.
"""

import pytest


@pytest.fixture(autouse=True)
def isolated_test_database(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "sqlite:///:memory:")
