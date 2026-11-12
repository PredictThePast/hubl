from flask import request
from flask.sessions import SecureCookieSessionInterface


class HublSessionInterface(SecureCookieSessionInterface):
    def get_cookie_secure(self, app):
        mode = app.config.get("COOKIE_SECURE", "auto")
        if mode == "true":
            return True
        if mode == "false":
            return False
        return request.is_secure