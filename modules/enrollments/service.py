from extensions import db
from models.enrollment import Enrollment
from models.course import Course
from models.user import User


def enroll_student(user_id, course_id):
    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    if course.status != "published":
        return {"error": "This course is not available for enrollment"}, 400

    existing_enrollment = Enrollment.query.filter_by(
        user_id=user_id,
        course_id=course_id
    ).first()

    if existing_enrollment:
        return {"error": "You are already enrolled in this course"}, 409

    enrollment = Enrollment(
        user_id=user_id,
        course_id=course_id
    )

    db.session.add(enrollment)
    db.session.commit()

    return {
        "message": "Successfully enrolled in course",
        "enrollment": {
            "id": enrollment.id,
            "user_id": enrollment.user_id,
            "course_id": enrollment.course_id,
            "enrolled_at": enrollment.enrolled_at.isoformat()
        }
    }, 201


def get_student_enrollments(user_id):
    enrollments = Enrollment.query.filter_by(user_id=user_id).all()

    results = []

    for enrollment in enrollments:
        course = db.session.get(Course, enrollment.course_id)

        if course:
            results.append({
                "enrollment_id": enrollment.id,
                "course": {
                    "id": course.id,
                    "title": course.title,
                    "description": course.description,
                    "thumbnail_url": course.thumbnail_url,
                    "status": course.status
                },
                "enrolled_at": enrollment.enrolled_at.isoformat()
            })

    return {"enrollments": results}, 200


def get_course_enrollments(course_id, user_id):
    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    user = db.session.get(User, user_id)

    if user.role != "admin" and (
        user.role != "instructor" or course.instructor_id != user_id
    ):
        return {"error": "You are not authorized to view these enrollments"}, 403

    enrollments = Enrollment.query.filter_by(course_id=course_id).all()

    results = []

    for enrollment in enrollments:
        student = db.session.get(User, enrollment.user_id)

        if student:
            results.append({
                "enrollment_id": enrollment.id,
                "student": {
                    "id": student.id,
                    "full_name": student.full_name,
                    "email": student.email
                },
                "enrolled_at": enrollment.enrolled_at.isoformat()
            })

    return {
        "course": course.title,
        "total_students": len(results),
        "enrollments": results
    }, 200


def unenroll_student(enrollment_id, user_id):
    enrollment = db.session.get(Enrollment, enrollment_id)

    if not enrollment:
        return {"error": "Enrollment not found"}, 404

    user = db.session.get(User, user_id)

    if enrollment.user_id != user_id and user.role != "admin":
        return {"error": "You are not authorized to delete this enrollment"}, 403

    db.session.delete(enrollment)
    db.session.commit()

    return {"message": "Successfully unenrolled from course"}, 200
