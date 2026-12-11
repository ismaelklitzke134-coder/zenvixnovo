"""Central registry for the modular application blueprints."""

from collections.abc import Iterator

from flask import Blueprint

from app.accounts import accounts
from app.admin import admin
from app.auth import auth
from app.companies import companies
from app.core.routes import core
from app.profiles import profiles
from app.reviews import reviews
from app.search.routes import search
from app.services import services
from app.subscriptions import subscriptions
from app.support import support


def iter_blueprints() -> Iterator[Blueprint]:
    """Yield every application module blueprint in registration order."""

    yield from (
        core,
        auth,
        accounts,
        profiles,
        companies,
        services,
        search,
        subscriptions,
        reviews,
        admin,
        support,
    )
