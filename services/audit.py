import logging

from flask import g, request

from database import db
from database.models import AuditLog

log = logging.getLogger(__name__)


def record(action, target_type, target_name, meta=None, user=None):
    """Write one audit entry for a successful action. Never raises."""
    user = user or g.get("user")
    try:
        db.session.add(AuditLog(
            user_id=user.id if user else None,
            username=user.username if user else "anonymous",
            action=str(action)[:32],
            target_type=str(target_type)[:16],
            target_name=str(target_name)[:128],
            meta=meta or {},
            ip=(request.remote_addr or "")[:45],
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        log.exception("Could not write audit entry for %s", action)