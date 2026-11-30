
from datetime import datetime, timezone

from extensions import db
from models.lesson_progress import LessonProgress
from models.lesson import Lesson
from models.course import Course
from models.enrollment import Enrollment
from models.user import User


def complete_lesson(user_id, lesson_id):
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role != "student":
        return {"error": "Only students can complete lessons"}, 403

    lesson = db.session.get(Lesson, lesson_id)

    if not lesson:
        return {"error": "Lesson not found"}, 404

    course = db.session.get(Course, lesson.course_id)

    if course.status != "published":
        return {"error": "This course is not available"}, 403

    enrollment = Enrollment.query.filter_by(
        user_id=user_id,
        course_id=course.id
    ).first()

    if not enrollment:
        return {"error": "You must enroll in this course first"}, 403

    progress = LessonProgress.query.filter_by(
        user_id=user_id,
        lesson_id=lesson_id
    ).first()

    if progress and progress.completed:
        return {"message": "Lesson already completed"}, 200

    if not progress:
        progress = LessonProgress(
            user_id=user_id,
            lesson_id=lesson_id
        )
        db.session.add(progress)

    progress.completed = True
    progress.completed_at = datetime.now(timezone.utc)

    db.session.commit()

    return {
        "message": "Lesson marked as completed",
        "progress": {
            "id": progress.id,
            "user_id": progress.user_id,
            "lesson_id": progress.lesson_id,
            "completed": progress.completed,
            "completed_at": progress.completed_at.isoformat()
        }
    }, 200


def get_lesson_progress(user_id, lesson_id):
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    lesson = db.session.get(Lesson, lesson_id)

    if not lesson:
        return {"error": "Lesson not found"}, 404

    course = db.session.get(Course, lesson.course_id)

    if user.role == "student":
        enrollment = Enrollment.query.filter_by(
            user_id=user_id,
            course_id=course.id
        ).first()

        if not enrollment:
            return {"error": "You are not enrolled in this course"}, 403

        progress = LessonProgress.query.filter_by(
            user_id=user_id,
            lesson_id=lesson_id
        ).first()

        return {
            "lesson_id": lesson_id,
            "completed": progress.completed if progress else False,
            "completed_at": (
                progress.completed_at.isoformat()
                if progress and progress.completed_at else None
            )
        }, 200

    if user.role == "instructor":
        if course.instructor_id != user_id:
            return {"error": "You are not authorized to view this progress"}, 403

    elif user.role != "admin":
        return {"error": "Unauthorized"}, 403

    progress_records = LessonProgress.query.filter_by(
        lesson_id=lesson_id
    ).all()

    results = []

    for progress in progress_records:
        student = db.session.get(User, progress.user_id)

        if student:
            results.append({
                "student_id": student.id,
                "full_name": student.full_name,
                "completed": progress.completed,
                "completed_at": (
                    progress.completed_at.isoformat()
                    if progress.completed_at else None
                )
            })

    return {
        "lesson_id": lesson_id,
        "total_students": len(results),
        "progress": results
    }, 200


def get_my_progress(user_id):
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    if user.role != "student":
        return {"error": "Only students can access this endpoint"}, 403

    progress_records = LessonProgress.query.filter_by(
        user_id=user_id
    ).all()

    results = []

    for progress in progress_records:
        lesson = db.session.get(Lesson, progress.lesson_id)

        if not lesson:
            continue

        course = db.session.get(Course, lesson.course_id)

        results.append({
            "lesson": {
                "id": lesson.id,
                "title": lesson.title,
                "position": lesson.position
            },
            "course": {
                "id": course.id,
                "title": course.title
            },
            "completed": progress.completed,
            "completed_at": (
                progress.completed_at.isoformat()
                if progress.completed_at else None
            )
        })

    return {
        "total_lessons_tracked": len(results),
        "completed_lessons": sum(
            1 for item in results if item["completed"]
        ),
        "progress": results
    }, 200


def get_course_progress(user_id, course_id):
    user = db.session.get(User, user_id)

    if not user:
        return {"error": "User not found"}, 404

    course = db.session.get(Course, course_id)

    if not course:
        return {"error": "Course not found"}, 404

    if user.role == "student":
        enrollment = Enrollment.query.filter_by(
            user_id=user_id,
            course_id=course_id
        ).first()

        if not enrollment:
            return {"error": "You are not enrolled in this course"}, 403

        student_id = user_id

    elif user.role == "instructor":
        if course.instructor_id != user_id:
            return {"error": "You are not authorized to view this course"}, 403

        student_id = None

    elif user.role == "admin":
        student_id = None

    else:
        return {"error": "Unauthorized"}, 403

    lessons = Lesson.query.filter_by(
        course_id=course_id
    ).all()

    total_lessons = len(lessons)

    if student_id is not None:
        progress_records = LessonProgress.query.filter_by(
            user_id=student_id
        ).filter(
            LessonProgress.lesson_id.in_(
                [lesson.id for lesson in lessons]
            )
        ).all()

        completed_lessons = sum(
            1 for progress in progress_records if progress.completed
        )

        percentage = (
            round((completed_lessons / total_lessons) * 100, 2)
            if total_lessons else 0
        )

        return {
            "course": course.title,
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "remaining_lessons": total_lessons - completed_lessons,
            "progress_percentage": percentage
        }, 200

    enrollments = Enrollment.query.filter_by(
        course_id=course_id
    ).all()

    student_progress = []

    for enrollment in enrollments:
        progress_records = LessonProgress.query.filter_by(
            user_id=enrollment.user_id
        ).filter(
            LessonProgress.lesson_id.in_(
                [lesson.id for lesson in lessons]
            )
        ).all()

        completed = sum(
            1 for progress in progress_records if progress.completed
        )

        student = db.session.get(User, enrollment.user_id)

        if student:
            percentage = (
                round((completed / total_lessons) * 100, 2)
                if total_lessons else 0
            )

            student_progress.append({
                "student_id": student.id,
                "full_name": student.full_name,
                "completed_lessons": completed,
                "total_lessons": total_lessons,
                "progress_percentage": percentage
            })

    return {
        "course": course.title,
        "total_students": len(student_progress),
        "student_progress": student_progress
    }, 200
