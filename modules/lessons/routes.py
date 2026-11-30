from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from modules.lessons.service import (
    create_lesson,
    get_course_lessons,
    get_lesson_details,
    update_lesson,
    delete_lesson
)


lesson_bp = Blueprint(
    "lessons",
    __name__,
    url_prefix="/lessons"
)


@lesson_bp.route("/", methods=["POST"])
@jwt_required()
def create():
    user_id = int(get_jwt_identity())

    data = request.get_json() or {}

    response, status_code = create_lesson(data, user_id)

    return jsonify(response), status_code


@lesson_bp.route("/course/<int:course_id>", methods=["GET"])
@jwt_required()
def course_lessons(course_id):
    user_id = int(get_jwt_identity())

    response, status_code = get_course_lessons(course_id, user_id)

    return jsonify(response), status_code


@lesson_bp.route("/<int:lesson_id>", methods=["GET"])
@jwt_required()
def get_lesson(lesson_id):
    user_id = int(get_jwt_identity())

    response, status_code = get_lesson_details(lesson_id, user_id)

    return jsonify(response), status_code


@lesson_bp.route("/<int:lesson_id>", methods=["PUT"])
@jwt_required()
def update(lesson_id):
    user_id = int(get_jwt_identity())

    data = request.get_json() or {}

    response, status_code = update_lesson(lesson_id, data, user_id)

    return jsonify(response), status_code


@lesson_bp.route("/<int:lesson_id>", methods=["DELETE"])
@jwt_required()
def delete(lesson_id):
    user_id = int(get_jwt_identity())

    response, status_code = delete_lesson(lesson_id, user_id)

    return jsonify(response), status_code
