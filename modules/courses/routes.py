from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity,
    verify_jwt_in_request
)

from modules.courses.service import (
    create_course,
    get_all_courses,
    get_my_courses,
    get_course_details,
    update_course,
    delete_course
)


course_bp = Blueprint(
    "courses",
    __name__,
    url_prefix="/courses"
)


@course_bp.route("/", methods=["POST"])
@jwt_required()
def create():
    user_id = int(get_jwt_identity())

    data = request.get_json() or {}

    response, status_code = create_course(data, user_id)

    return jsonify(response), status_code


@course_bp.route("/", methods=["GET"])
def get_courses():
    response, status_code = get_all_courses()

    return jsonify(response), status_code


@course_bp.route("/my-courses", methods=["GET"])
@jwt_required()
def my_courses():
    user_id = int(get_jwt_identity())

    response, status_code = get_my_courses(user_id)

    return jsonify(response), status_code


@course_bp.route("/<int:course_id>", methods=["GET"])
def get_course(course_id):
    verify_jwt_in_request(optional=True)

    identity = get_jwt_identity()
    user_id = int(identity) if identity else None

    response, status_code = get_course_details(course_id, user_id)

    return jsonify(response), status_code


@course_bp.route("/<int:course_id>", methods=["PUT"])
@jwt_required()
def update(course_id):
    user_id = int(get_jwt_identity())

    data = request.get_json() or {}

    response, status_code = update_course(course_id, data, user_id)

    return jsonify(response), status_code


@course_bp.route("/<int:course_id>", methods=["DELETE"])
@jwt_required()
def delete(course_id):
    user_id = int(get_jwt_identity())

    response, status_code = delete_course(course_id, user_id)

    return jsonify(response), status_code
