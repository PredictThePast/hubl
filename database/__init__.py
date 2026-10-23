# database/__init__.py
from .extensions import db, migrate

__all__ = ["db", "migrate"]