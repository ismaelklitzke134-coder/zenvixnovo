"""Authentication module boundary; business flows are not implemented here."""

from flask import Blueprint

auth = Blueprint("auth", __name__)
