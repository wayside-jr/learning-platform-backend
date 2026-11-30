from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from modules.quizzes.service import (
    create_quiz,
    add_question,
    get_lesson_quizzes,
    get_quiz_details,
    start_quiz_attempt,
    submit_quiz_attempt,
    get_attempt_result
)

quiz_bp = Blueprint("quizzes", __name__, url_prefix="/quizzes")


@quiz_bp.route("/", methods=["POST"])
@jwt_required()
def create():
    result, status = create_quiz(
        request.get_json() or {},
        int(get_jwt_identity())
    )
    return jsonify(result), status


@quiz_bp.route("/<int:quiz_id>/questions", methods=["POST"])
@jwt_required()
def add_quiz_question(quiz_id):
    result, status = add_question(
        quiz_id,
        request.get_json() or {},
        int(get_jwt_identity())
    )
    return jsonify(result), status


@quiz_bp.route("/lessons/<int:lesson_id>", methods=["GET"])
@jwt_required()
def lesson_quizzes(lesson_id):
    result, status = get_lesson_quizzes(
        lesson_id,
        int(get_jwt_identity())
    )
    return jsonify(result), status


@quiz_bp.route("/<int:quiz_id>", methods=["GET"])
@jwt_required()
def details(quiz_id):
    result, status = get_quiz_details(
        quiz_id,
        int(get_jwt_identity())
    )
    return jsonify(result), status


@quiz_bp.route("/<int:quiz_id>/attempts", methods=["POST"])
@jwt_required()
def start_attempt(quiz_id):
    result, status = start_quiz_attempt(
        quiz_id,
        int(get_jwt_identity())
    )
    return jsonify(result), status


@quiz_bp.route("/attempts/<int:attempt_id>/submit", methods=["POST"])
@jwt_required()
def submit_attempt(attempt_id):
    result, status = submit_quiz_attempt(
        attempt_id,
        request.get_json() or {},
        int(get_jwt_identity())
    )
    return jsonify(result), status


@quiz_bp.route("/attempts/<int:attempt_id>/result", methods=["GET"])
@jwt_required()
def attempt_result(attempt_id):
    result, status = get_attempt_result(
        attempt_id,
        int(get_jwt_identity())
    )
    return jsonify(result), status