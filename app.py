from importlib import import_module

from flask import Flask
from config import Config
from blueprints import home

MODULES = [
    ("containers", Config.ENABLE_CONTAINERS),
    ("logs", Config.ENABLE_LOGS),
    ("vms", Config.ENABLE_VMS),
]

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.register_blueprint(home.bp)

    active_modules = set()
    for name, enabled in MODULES:
        if enabled:
            module = import_module(f"blueprints.{name}")
            app.register_blueprint(module.bp)
            active_modules.add(name)

    @app.context_processor
    def inject_modules():
        return {"active_modules": active_modules}
    
    #rever esta parte!!! isto vs cached assets do nginx
    @app.url_defaults
    def add_static_version(endpoint, values):
        if endpoint == "static" and "filename" in values:
            path = os.path.join(app.static_folder, values["filename"])
            try:
                values["v"] = int(os.path.getmtime(path))
            except OSError:
                pass
        
    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)