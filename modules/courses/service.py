from extensions import db
from models.course import Course
from models.user import User
from models.enrollment import Enrollment
from models.lesson import Lesson


def serialize_course(course):
    return {
        "id": course.id,
        "instructor_id": course.instructor_id,
        "title": course.title,
        "description": course.description,
        "thumbnail_url": course.thumbnail_url,
        "status": course.status,
        "created_at": course.created_at.isoformat()
    }


def create_course(data, user_id):
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role not in ["instructor", "admin"]:
        return {"error": "Only instructors and admins can create courses"}, 403

    title = data.get("title")

    if not title or not title.strip():
        return {"error": "Course title is required"}, 400

    if user.role == "instructor":
        instructor_id = user.id
    else:
        instructor_id = data.get("instructor_id")

        if not instructor_id:
            return {"error": "instructor_id is required for admins"}, 400

        try:
            instructor_id = int(instructor_id)
        except (ValueError, TypeError):
            return {"error": "Invalid instructor_id"}, 400

        instructor = db.session.get(User, instructor_id)

        if not instructor or instructor.role != "instructor":
            return {"error": "Invalid instructor"}, 400

    status = data.get("status", "draft")

    if status not in ["draft", "published", "archived"]:
        return {"error": "Invalid course status"}, 400

    course = Course(
        instructor_id=instructor_id,
        title=title.strip(),
        description=data.get("description"),
        thumbnail_url=data.get("thumbnail_url"),
        status=status
    )

    db.session.add(course)
    db.session.commit()

    return {
        "message": "Course created successfully",
        "course": serialize_course(course)
    }, 201


def get_all_courses():
    courses = Course.query.filter_by(status="published").all()

    return {
        "courses": [serialize_course(course) for course in courses],
        "total": len(courses)
    }, 200


def get_my_courses(user_id):
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role not in ["instructor", "admin"]:
        return {"error": "Unauthorized"}, 403

    query = Course.query

    if user.role == "instructor":
        query = query.filter_by(instructor_id=user_id)

    courses = query.all()

    return {
        "courses": [serialize_course(course) for course in courses],
        "total": len(courses)
    }, 200


def get_course_details(course_id, user_id=None):
    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    if course.status != "published":
        if user_id is None:
            return {"error": "Course not found"}, 404

        user = db.session.get(User, user_id)

        if not user:
            return {"error": "User not found"}, 404

        if user.role != "admin" and (
            user.role != "instructor" or course.instructor_id != user_id
        ):
            return {"error": "You are not authorized to view this course"}, 403

    return {
        "course": serialize_course(course)
    }, 200


def update_course(course_id, data, user_id):
    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role != "admin" and (
        user.role != "instructor" or course.instructor_id != user_id
    ):
        return {"error": "You are not authorized to update this course"}, 403

    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return {"error": "Course title cannot be empty"}, 400

        course.title = data["title"].strip()

    if "description" in data:
        course.description = data["description"]

    if "thumbnail_url" in data:
        course.thumbnail_url = data["thumbnail_url"]

    if "status" in data:
        if data["status"] not in ["draft", "published", "archived"]:
            return {"error": "Invalid course status"}, 400

        course.status = data["status"]

    db.session.commit()

    return {
        "message": "Course updated successfully",
        "course": serialize_course(course)
    }, 200


def delete_course(course_id, user_id):
    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role != "admin" and (
        user.role != "instructor" or course.instructor_id != user_id
    ):
        return {"error": "You are not authorized to delete this course"}, 403

    has_enrollments = Enrollment.query.filter_by(
        course_id=course_id
    ).first()

    has_lessons = Lesson.query.filter_by(
        course_id=course_id
    ).first()

    if has_enrollments or has_lessons:
        return {
            "error": "Cannot delete a course with existing enrollments or lessons"
        }, 409

    db.session.delete(course)
    db.session.commit()

    return {"message": "Course deleted successfully"}, 200
