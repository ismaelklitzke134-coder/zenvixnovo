"""Subscription module boundary; billing is intentionally deferred."""

from flask import Blueprint

subscriptions = Blueprint("subscriptions", __name__)
