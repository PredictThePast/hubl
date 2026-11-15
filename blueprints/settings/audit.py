from datetime import timezone

from flask import jsonify, render_template, request
from sqlalchemy import String, cast, or_

from database import db
from database.models import AuditLog
from . import bp

PER_PAGE = 50


def _iso(dt):
    # SQLite devolve datas sem fuso; guardámos tudo em UTC
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _filtered(q, action):
    stmt = db.select(AuditLog)
    if q:
        stmt = stmt.where(or_(
            AuditLog.username.icontains(q, autoescape=True),
            AuditLog.action.icontains(q, autoescape=True),
            AuditLog.target_name.icontains(q, autoescape=True),
            AuditLog.ip.icontains(q, autoescape=True),
            cast(AuditLog.meta, String).icontains(q, autoescape=True),
        ))
    if action:
        stmt = stmt.where(AuditLog.action == action)
    return stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())


@bp.route("/audit")
def audit_index():
    actions = db.session.scalars(
        db.select(AuditLog.action).distinct().order_by(AuditLog.action)
    ).all()
    return render_template(
        "settings/audit/audit.html",
        actions=actions,
        q=request.args.get("q", "").strip(),
        action=request.args.get("action", "").strip(),
        page=request.args.get("page", 1, type=int),
    )


@bp.route("/audit/events")
def audit_events():
    q = request.args.get("q", "").strip()
    action = request.args.get("action", "").strip()
    page = request.args.get("page", 1, type=int)

    pagination = db.paginate(
        _filtered(q, action), page=page, per_page=PER_PAGE, error_out=False,
    )
    return jsonify(
        events=[{
            "id": e.id,
            "created_at": _iso(e.created_at),
            "username": e.username,
            "action": e.action,
            "target_type": e.target_type,
            "target_name": e.target_name,
            "ip": e.ip,
            "meta": e.meta or {},
        } for e in pagination.items],
        page=pagination.page,
        pages=pagination.pages,
        total=pagination.total,
        has_prev=pagination.has_prev,
        has_next=pagination.has_next,
    )