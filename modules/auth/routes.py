from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity

from models.user import User
from modules.auth.service import register_user, login_user


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}

    response, status_code = register_user(data)

    return jsonify(response), status_code


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    response, status_code = login_user(data)

    if status_code == 200:
        user = User.query.filter_by(email=data["email"].strip().lower()).first()

        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role}
        )

        response["access_token"] = access_token

    return jsonify(response), status_code


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_current_user():
    user_id = get_jwt_identity()

    user = db_user = User.query.get(user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role
        }
    }), 200
