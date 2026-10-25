from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect()

# In-memory counters: fine with a single gunicorn worker (your current setup).
# With several workers each one counts separately; use Redis then.
limiter = Limiter(key_func=get_remote_address, storage_uri="memory://")