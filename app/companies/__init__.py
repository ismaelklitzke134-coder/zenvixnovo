"""Company module boundary; company workflows are intentionally deferred."""

from flask import Blueprint

companies = Blueprint("companies", __name__)
