"""Service module boundary; business flows are intentionally deferred."""

from flask import Blueprint

services = Blueprint("services", __name__)
