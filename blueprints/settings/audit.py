from flask import Blueprint, render_template, request
from sqlalchemy import or_

from database import db
from database.models import AuditLog

bp = Blueprint("audit", __name__, url_prefix="/audit")

PER_PAGE = 50


@bp.route("/")
def audit_index():
    q = request.args.get("q", "").strip()
    action = request.args.get("action", "").strip()
    status = request.args.get("status", "").strip()
    page = request.args.get("page", 1, type=int)

    query = AuditLog.query
    if q:
        query = query.filter(or_(
            AuditLog.username.icontains(q, autoescape=True),
            AuditLog.action.icontains(q, autoescape=True),
            AuditLog.target_name.icontains(q, autoescape=True),
            AuditLog.detail.icontains(q, autoescape=True),
            AuditLog.ip.icontains(q, autoescape=True),
        ))
    if action:
        query = query.filter(AuditLog.action == action)
    if status in ("ok", "failed"):
        query = query.filter(AuditLog.success.is_(status == "ok"))

    pagination = db.paginate(
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()),
        page=page, per_page=PER_PAGE, error_out=False,
    )
    actions = [a for (a,) in db.session.query(AuditLog.action).distinct().order_by(AuditLog.action)]

    return render_template(
        "settings/audit/index.html", pagination=pagination, events=pagination.items,
        actions=actions, q=q, action=action, status=status,
    )