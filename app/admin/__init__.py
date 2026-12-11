"""Administrative module boundary; privileged operations are deferred."""

from flask import Blueprint

admin = Blueprint("admin", __name__)
