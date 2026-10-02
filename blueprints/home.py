import json
from collections import defaultdict

from flask import Blueprint, render_template, current_app, flash

bp = Blueprint("home", __name__)

LEGACY_KEYS = {"nome": "name", "grupo": "group"}


def _normalize(entry):
    if not isinstance(entry, dict):
        return None
    data = {LEGACY_KEYS.get(k, k): v for k, v in entry.items()}
    if not data.get("name") or not data.get("url"):
        return None
    data["name"] = str(data["name"])
    return data


@bp.route("/")
def index():
    groups = defaultdict(list)
    skipped = 0
    try:
        with open(current_app.config["BOOKMARKS_FILE"], encoding="utf-8") as f:
            bookmarks = json.load(f)
        for entry in bookmarks:
            b = _normalize(entry)
            if b is None:
                skipped += 1
                continue
            groups[b.get("group") or "Other"].append(b)
        if skipped:
            flash(f"{skipped} bookmark(s) skipped: 'name' and 'url' are required", "error")
    except FileNotFoundError:
        flash("Bookmarks file not found", "error")
    except json.JSONDecodeError as e:
        flash(f"Invalid bookmarks JSON: {e}", "error")
    return render_template("home/index.html", groups=dict(groups))