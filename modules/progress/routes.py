from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from modules.progress.service import (
    complete_lesson,
    get_lesson_progress,
    get_my_progress,
    get_course_progress
)


progress_bp = Blueprint(
    "progress",
    __name__,
    url_prefix="/progress"
)


@progress_bp.route("/lessons/<int:lesson_id>/complete", methods=["POST"])
@jwt_required()
def complete(lesson_id):
    user_id = int(get_jwt_identity())

    response, status_code = complete_lesson(user_id, lesson_id)

    return jsonify(response), status_code


@progress_bp.route("/lessons/<int:lesson_id>", methods=["GET"])
@jwt_required()
def lesson_progress(lesson_id):
    user_id = int(get_jwt_identity())

    response, status_code = get_lesson_progress(user_id, lesson_id)

    return jsonify(response), status_code


@progress_bp.route("/my-progress", methods=["GET"])
@jwt_required()
def my_progress():
    user_id = int(get_jwt_identity())

    response, status_code = get_my_progress(user_id)

    return jsonify(response), status_code


@progress_bp.route("/courses/<int:course_id>", methods=["GET"])
@jwt_required()
def course_progress(course_id):
    user_id = int(get_jwt_identity())

    response, status_code = get_course_progress(user_id, course_id)

    return jsonify(response), status_code
