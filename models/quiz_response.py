from extensions import db


class QuizResponse(db.Model):
    __tablename__ = "quiz_responses"

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("quiz_attempts.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    selected_option_id = db.Column(db.Integer, db.ForeignKey("answer_options.id"), nullable=True)
    written_answer = db.Column(db.Text, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("attempt_id", "question_id", name="unique_attempt_question"),
    )
