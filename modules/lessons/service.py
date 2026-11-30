from extensions import db
from models.lesson import Lesson
from models.course import Course
from models.user import User
from models.enrollment import Enrollment
from models.lesson_progress import LessonProgress
from models.quiz import Quiz


def serialize_lesson(lesson):
    return {
        "id": lesson.id,
        "course_id": lesson.course_id,
        "title": lesson.title,
        "content": lesson.content,
        "video_url": lesson.video_url,
        "position": lesson.position,
        "created_at": lesson.created_at.isoformat()
    }


def check_course_access(course, user):
    if user.role == "admin":
        return True

    if user.role == "instructor":
        return course.instructor_id == user.id

    enrollment = Enrollment.query.filter_by(
        user_id=user.id,
        course_id=course.id
    ).first()

    return enrollment is not None and course.status == "published"


def create_lesson(data, user_id):
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role not in ["instructor", "admin"]:
        return {"error": "Only instructors and admins can create lessons"}, 403

    course_id = data.get("course_id")
    title = data.get("title")
    position = data.get("position")

    if not course_id or not title or position is None:
        return {"error": "course_id, title and position are required"}, 400

    try:
        course_id = int(course_id)
        position = int(position)
    except (ValueError, TypeError):
        return {"error": "Invalid course_id or position"}, 400

    if position < 1:
        return {"error": "Position must be greater than zero"}, 400

    if not isinstance(title, str) or not title.strip():
        return {"error": "Lesson title cannot be empty"}, 400

    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    if user.role == "instructor" and course.instructor_id != user_id:
        return {"error": "You cannot add lessons to this course"}, 403

    existing_position = Lesson.query.filter_by(
        course_id=course_id,
        position=position
    ).first()

    if existing_position:
        return {"error": "This lesson position is already occupied"}, 409

    lesson = Lesson(
        course_id=course_id,
        title=title.strip(),
        content=data.get("content"),
        video_url=data.get("video_url"),
        position=position
    )

    db.session.add(lesson)
    db.session.commit()

    return {
        "message": "Lesson created successfully",
        "lesson": serialize_lesson(lesson)
    }, 201


def get_course_lessons(course_id, user_id):
    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if not check_course_access(course, user):
        return {"error": "You are not authorized to access these lessons"}, 403

    lessons = Lesson.query.filter_by(
        course_id=course_id
    ).order_by(Lesson.position.asc()).all()

    return {
        "course": course.title,
        "total_lessons": len(lessons),
        "lessons": [serialize_lesson(lesson) for lesson in lessons]
    }, 200


def get_lesson_details(lesson_id, user_id):
    lesson = db.session.get(Lesson, lesson_id)

    if not lesson:
        return {"error": "Lesson not found"}, 404

    course = db.session.get(Course, lesson.course_id)
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if not check_course_access(course, user):
        return {"error": "You are not authorized to access this lesson"}, 403

    return {"lesson": serialize_lesson(lesson)}, 200


def update_lesson(lesson_id, data, user_id):
    lesson = db.session.get(Lesson, lesson_id)

    if not lesson:
        return {"error": "Lesson not found"}, 404

    course = db.session.get(Course, lesson.course_id)
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role != "admin" and (
        user.role != "instructor" or course.instructor_id != user_id
    ):
        return {"error": "You are not authorized to update this lesson"}, 403

    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return {"error": "Lesson title cannot be empty"}, 400

        lesson.title = data["title"].strip()

    if "content" in data:
        lesson.content = data["content"]

    if "video_url" in data:
        lesson.video_url = data["video_url"]

    if "position" in data:
        try:
            new_position = int(data["position"])
        except (ValueError, TypeError):
            return {"error": "Invalid position"}, 400

        if new_position < 1:
            return {"error": "Position must be greater than zero"}, 400

        existing_position = Lesson.query.filter(
            Lesson.course_id == lesson.course_id,
            Lesson.position == new_position,
            Lesson.id != lesson.id
        ).first()

        if existing_position:
            return {"error": "This lesson position is already occupied"}, 409

        lesson.position = new_position

    db.session.commit()

    return {
        "message": "Lesson updated successfully",
        "lesson": serialize_lesson(lesson)
    }, 200


def delete_lesson(lesson_id, user_id):
    lesson = db.session.get(Lesson, lesson_id)

    if not lesson:
        return {"error": "Lesson not found"}, 404

    course = db.session.get(Course, lesson.course_id)
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role != "admin" and (
        user.role != "instructor" or course.instructor_id != user_id
    ):
        return {"error": "You are not authorized to delete this lesson"}, 403

    has_progress = LessonProgress.query.filter_by(
        lesson_id=lesson_id
    ).first()

    has_quizzes = Quiz.query.filter_by(
        lesson_id=lesson_id
    ).first()

    if has_progress or has_quizzes:
        return {
            "error": "Cannot delete a lesson with existing progress records or quizzes"
        }, 409

    db.session.delete(lesson)
    db.session.commit()

    return {"message": "Lesson deleted successfully"}, 200
