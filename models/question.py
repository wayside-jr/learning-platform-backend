from extensions import db


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=False)
    question_text = db.Column(db.Text, nullable=False)

    question_type = db.Column(
        db.String(30),
        nullable=False,
        default="multiple_choice"
    )

    points = db.Column(db.Integer, nullable=False, default=1)
