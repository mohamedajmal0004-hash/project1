import os
from datetime import date
from flask import Flask, g, render_template
from config import Config
import models
from utils.auth import get_csrf_token, load_current_user, verify_csrf_token
from utils.seed import ensure_demo_account


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("TESTING"):
        os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)

    app.teardown_appcontext(models.close_db)

    with app.app_context():
        models.init_db()
        if app.config.get("AUTO_SEED_DEMO", False):
            ensure_demo_account()

    @app.before_request
    def _before_request():
        load_current_user()
        verify_csrf_token()

    @app.after_request
    def _security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.context_processor
    def _inject_globals():
        return {
            "csrf_token": get_csrf_token,
            "current_user": g.get("user"),
            "current_profile": g.get("profile"),
            "today_iso": date.today().isoformat(),
            "current_year": date.today().year,
        }

    # Register blueprints
    from routes.main import bp as main_bp
    from routes.auth import bp as auth_bp
    from routes.checklist import bp as checklist_bp
    from routes.weight import bp as weight_bp
    from routes.plans import bp as plans_bp
    from routes.analytics import bp as analytics_bp
    from routes.settings import bp as settings_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(checklist_bp)
    app.register_blueprint(weight_bp)
    app.register_blueprint(plans_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(settings_bp)

    @app.errorhandler(404)
    def not_found(err):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(err):
        return render_template("errors/500.html"), 500

    @app.cli.command("seed-demo")
    def seed_demo_cmd():
        """Seed the demo transformation account."""
        created = ensure_demo_account()
        print("Demo account created (demo@fittrack.ai / FitTrack@2026)" if created else "Demo account already exists.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
