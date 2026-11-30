
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from modules.enrollments.service import (
    enroll_student,
    get_student_enrollments,
    get_course_enrollments,
    unenroll_student
)


enrollment_bp = Blueprint(
    "enrollments",
    __name__,
    url_prefix="/enrollments"
)


@enrollment_bp.route("/", methods=["POST"])
@jwt_required()
def enroll():
    user_id = int(get_jwt_identity())

    data = request.get_json() or {}
    course_id = data.get("course_id")

    if not course_id:
        return jsonify({"error": "course_id is required"}), 400

    try:
        course_id = int(course_id)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid course_id"}), 400

    response, status_code = enroll_student(user_id, course_id)

    return jsonify(response), status_code


@enrollment_bp.route("/my-courses", methods=["GET"])
@jwt_required()
def my_courses():
    user_id = int(get_jwt_identity())

    response, status_code = get_student_enrollments(user_id)

    return jsonify(response), status_code


@enrollment_bp.route("/course/<int:course_id>", methods=["GET"])
@jwt_required()
def course_students(course_id):
    user_id = int(get_jwt_identity())

    response, status_code = get_course_enrollments(course_id, user_id)

    return jsonify(response), status_code


@enrollment_bp.route("/<int:enrollment_id>", methods=["DELETE"])
@jwt_required()
def unenroll(enrollment_id):
    user_id = int(get_jwt_identity())

    response, status_code = unenroll_student(enrollment_id, user_id)

    return jsonify(response), status_code
