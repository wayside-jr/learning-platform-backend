from datetime import datetime, timezone

from extensions import db
from models.user import User
from models.course import Course
from models.lesson import Lesson
from models.enrollment import Enrollment
from models.quiz import Quiz
from models.question import Question
from models.answer_option import AnswerOption
from models.quiz_attempt import QuizAttempt
from models.quiz_response import QuizResponse


def get_user(user_id):
    return db.session.get(User, user_id)


def check_lesson_access(user, lesson):
    course = db.session.get(Course, lesson.course_id)

    if not course:
        return False

    if user.role == "admin":
        return True

    if user.role == "instructor":
        return course.instructor_id == user.id

    if user.role == "student":
        enrollment = Enrollment.query.filter_by(
            user_id=user.id,
            course_id=course.id
        ).first()

        return course.status == "published" and enrollment is not None

    return False


def serialize_quiz(quiz):
    questions = Question.query.filter_by(quiz_id=quiz.id).all()

    return {
        "id": quiz.id,
        "lesson_id": quiz.lesson_id,
        "title": quiz.title,
        "pass_mark": quiz.pass_mark,
        "created_at": quiz.created_at.isoformat(),
        "total_questions": len(questions)
    }


def serialize_question(question, show_answers=False):
    options = AnswerOption.query.filter_by(
        question_id=question.id
    ).all()

    return {
        "id": question.id,
        "question_text": question.question_text,
        "question_type": question.question_type,
        "points": question.points,
        "options": [
            {
                "id": option.id,
                "option_text": option.option_text,
                **({"is_correct": option.is_correct} if show_answers else {})
            }
            for option in options
        ]
    }


def create_quiz(data, user_id):
    user = get_user(user_id)

    if not user or user.role not in ["instructor", "admin"]:
        return {"message": "Only instructors and admins can create quizzes."}, 403

    lesson_id = data.get("lesson_id")
    title = data.get("title")
    pass_mark = data.get("pass_mark", 50)

    if not lesson_id or not title:
        return {"message": "lesson_id and title are required."}, 400

    if not isinstance(pass_mark, (int, float)) or not 0 <= pass_mark <= 100:
        return {"message": "pass_mark must be between 0 and 100."}, 400

    lesson = db.session.get(Lesson, lesson_id)

    if not lesson:
        return {"message": "Lesson not found."}, 404

    if not check_lesson_access(user, lesson):
        return {"message": "You cannot create a quiz for this lesson."}, 403

    quiz = Quiz(
        lesson_id=lesson_id,
        title=title.strip(),
        pass_mark=pass_mark
    )

    db.session.add(quiz)
    db.session.commit()

    return {
        "message": "Quiz created successfully.",
        "quiz": serialize_quiz(quiz)
    }, 201


def add_question(quiz_id, data, user_id):
    user = get_user(user_id)

    if not user or user.role not in ["instructor", "admin"]:
        return {"message": "Only instructors and admins can add questions."}, 403

    quiz = db.session.get(Quiz, quiz_id)

    if not quiz:
        return {"message": "Quiz not found."}, 404

    lesson = db.session.get(Lesson, quiz.lesson_id)

    if not check_lesson_access(user, lesson):
        return {"message": "You cannot edit this quiz."}, 403

    question_text = data.get("question_text")
    question_type = data.get("question_type", "multiple_choice")
    points = data.get("points", 1)
    options = data.get("options")

    if not question_text or not isinstance(question_text, str):
        return {"message": "question_text is required."}, 400

    if question_type not in ["multiple_choice", "true_false"]:
        return {"message": "Only multiple_choice and true_false questions are supported."}, 400

    if not isinstance(points, int) or points < 1:
        return {"message": "points must be a positive integer."}, 400

    if not isinstance(options, list):
        return {"message": "options must be a list."}, 400

    if question_type == "multiple_choice" and len(options) < 2:
        return {"message": "Multiple-choice questions need at least two options."}, 400

    if question_type == "true_false" and len(options) != 2:
        return {"message": "True/false questions must have exactly two options."}, 400

    if any(
        not isinstance(option, dict)
        or not isinstance(option.get("option_text"), str)
        or not option["option_text"].strip()
        for option in options
    ):
        return {"message": "Every option must have a non-empty option_text."}, 400

    correct_count = sum(option.get("is_correct") is True for option in options)

    if correct_count != 1:
        return {"message": "Exactly one option must be marked is_correct: true."}, 400

    question = Question(
        quiz_id=quiz.id,
        question_text=question_text.strip(),
        question_type=question_type,
        points=points
    )

    db.session.add(question)
    db.session.flush()

    for option_data in options:
        option = AnswerOption(
            question_id=question.id,
            option_text=option_data["option_text"].strip(),
            is_correct=option_data.get("is_correct", False) is True
        )
        db.session.add(option)

    db.session.commit()

    return {
        "message": "Question added successfully.",
        "question": serialize_question(question, show_answers=True)
    }, 201


def get_lesson_quizzes(lesson_id, user_id):
    user = get_user(user_id)
    lesson = db.session.get(Lesson, lesson_id)

    if not user or not lesson:
        return {"message": "User or lesson not found."}, 404

    if not check_lesson_access(user, lesson):
        return {"message": "You do not have access to this lesson."}, 403

    quizzes = Quiz.query.filter_by(lesson_id=lesson_id).all()

    return {
        "quizzes": [serialize_quiz(quiz) for quiz in quizzes]
    }, 200


def get_quiz_details(quiz_id, user_id):
    user = get_user(user_id)
    quiz = db.session.get(Quiz, quiz_id)

    if not user or not quiz:
        return {"message": "User or quiz not found."}, 404

    lesson = db.session.get(Lesson, quiz.lesson_id)

    if not check_lesson_access(user, lesson):
        return {"message": "You do not have access to this quiz."}, 403

    show_answers = user.role in ["instructor", "admin"]

    questions = Question.query.filter_by(
        quiz_id=quiz.id
    ).all()

    return {
        "quiz": serialize_quiz(quiz),
        "questions": [
            serialize_question(question, show_answers)
            for question in questions
        ]
    }, 200


def start_quiz_attempt(quiz_id, user_id):
    user = get_user(user_id)
    quiz = db.session.get(Quiz, quiz_id)

    if not user or user.role != "student":
        return {"message": "Only students can attempt quizzes."}, 403

    if not quiz:
        return {"message": "Quiz not found."}, 404

    lesson = db.session.get(Lesson, quiz.lesson_id)

    if not check_lesson_access(user, lesson):
        return {"message": "You are not enrolled in this course."}, 403

    questions = Question.query.filter_by(quiz_id=quiz.id).all()

    if not questions:
        return {"message": "This quiz has no questions yet."}, 400

    attempt = QuizAttempt(
        user_id=user.id,
        quiz_id=quiz.id,
        started_at=datetime.now(timezone.utc)
    )

    db.session.add(attempt)
    db.session.commit()

    return {
        "message": "Quiz attempt started.",
        "attempt_id": attempt.id,
        "quiz_id": quiz.id,
        "started_at": attempt.started_at.isoformat()
    }, 201


def submit_quiz_attempt(attempt_id, data, user_id):
    user = get_user(user_id)
    attempt = db.session.get(QuizAttempt, attempt_id)

    if not user or not attempt:
        return {"message": "User or quiz attempt not found."}, 404

    if attempt.user_id != user.id:
        return {"message": "You cannot submit another student's attempt."}, 403

    if attempt.submitted_at is not None:
        return {"message": "This quiz attempt has already been submitted."}, 400

    responses = data.get("responses")

    if not isinstance(responses, list):
        return {"message": "responses must be a list."}, 400

    questions = Question.query.filter_by(
        quiz_id=attempt.quiz_id
    ).all()

    question_map = {question.id: question for question in questions}
    submitted_question_ids = set()

    for response in responses:
        if not isinstance(response, dict):
            return {"message": "Each response must be an object."}, 400

        question_id = response.get("question_id")
        option_id = response.get("selected_option_id")

        if question_id not in question_map:
            return {"message": "A question does not belong to this quiz."}, 400

        if question_id in submitted_question_ids:
            return {"message": "You cannot answer the same question twice."}, 400

        if not option_id:
            return {"message": "selected_option_id is required for each answer."}, 400

        question = question_map[question_id]

        option = AnswerOption.query.filter_by(
            id=option_id,
            question_id=question.id
        ).first()

        if not option:
            return {"message": "The selected option does not belong to this question."}, 400

        submitted_question_ids.add(question_id)

    total_points = sum(question.points for question in questions)
    earned_points = 0

    for response in responses:
        question = question_map[response["question_id"]]

        option = db.session.get(
            AnswerOption,
            response["selected_option_id"]
        )

        quiz_response = QuizResponse(
            attempt_id=attempt.id,
            question_id=question.id,
            selected_option_id=option.id
        )

        db.session.add(quiz_response)

        if option.is_correct:
            earned_points += question.points

    percentage = round((earned_points / total_points) * 100, 2)

    attempt.score = percentage
    attempt.submitted_at = datetime.now(timezone.utc)

    db.session.commit()

    quiz = db.session.get(Quiz, attempt.quiz_id)
    passed = percentage >= quiz.pass_mark

    return {
        "message": "Quiz submitted successfully.",
        "result": {
            "attempt_id": attempt.id,
            "score": percentage,
            "earned_points": earned_points,
            "total_points": total_points,
            "pass_mark": quiz.pass_mark,
            "passed": passed,
            "submitted_at": attempt.submitted_at.isoformat()
        }
    }, 200


def get_attempt_result(attempt_id, user_id):
    user = get_user(user_id)
    attempt = db.session.get(QuizAttempt, attempt_id)

    if not user or not attempt:
        return {"message": "User or quiz attempt not found."}, 404

    quiz = db.session.get(Quiz, attempt.quiz_id)
    lesson = db.session.get(Lesson, quiz.lesson_id)

    if user.role == "student":
        if attempt.user_id != user.id:
            return {"message": "You cannot view another student's result."}, 403

    elif user.role == "instructor":
        if lesson is None or not check_lesson_access(user, lesson):
            return {"message": "You cannot view this result."}, 403

    elif user.role != "admin":
        return {"message": "Access denied."}, 403

    if attempt.submitted_at is None:
        return {"message": "This quiz has not been submitted yet."}, 400

    total_points = sum(
        question.points
        for question in Question.query.filter_by(quiz_id=quiz.id).all()
    )

    earned_points = sum(
        question.points
        for response in QuizResponse.query.filter_by(
            attempt_id=attempt.id
        ).all()
        for question in [db.session.get(Question, response.question_id)]
        if question
        and response.selected_option_id
        and db.session.get(AnswerOption, response.selected_option_id).is_correct
    )

    return {
        "attempt_id": attempt.id,
        "quiz_title": quiz.title,
        "score": attempt.score,
        "earned_points": earned_points,
        "total_points": total_points,
        "pass_mark": quiz.pass_mark,
        "passed": attempt.score >= quiz.pass_mark,
        "submitted_at": attempt.submitted_at.isoformat()
    }, 200