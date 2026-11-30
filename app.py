
from flask import Flask
from sqlalchemy import text
from flask_cors import CORS

from config import Config
from extensions import db, migrate, jwt
from modules.auth import auth_bp
from modules.enrollments import enrollment_bp
from modules.courses import course_bp
from modules.lessons import lesson_bp
from modules.progress import progress_bp
from modules.quizzes import quiz_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(
        app,
        resources={
            r"/.*": {
                "origins": [
                    "http://localhost:5173",
                    "http://127.0.0.1:5173"
                ]
            }
        },
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    )

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(enrollment_bp)
    app.register_blueprint(course_bp)
    app.register_blueprint(lesson_bp)
    app.register_blueprint(progress_bp)
    app.register_blueprint(quiz_bp)

    import models

    @app.route("/")
    def home():
        return {"message": "Learning Platform API is running"}

    @app.route("/db-test")
    def db_test():
        try:
            with db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))

            return {"message": "Supabase PostgreSQL connected successfully"}, 200

        except Exception:
            app.logger.exception("Database connection failed")
            return {"error": "Database connection failed. Check server logs."}, 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
