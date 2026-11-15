from flask import g, request
from database import db
from database.models import AuditLog


def record(action, target_type, target_name, success, detail=""):
    db.session.add(AuditLog(
        user_id=g.user.id, username=g.user.username,
        action=action, target_type=target_type, target_name=target_name,
        success=success, detail=detail[:300], ip=request.remote_addr or "",
    ))
    db.session.commit()