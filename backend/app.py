from flask import Flask, jsonify, request
from flask_cors import CORS

from database import create_tables, get_connection
from agent import (
    adapt_learning_plan,
    chat_with_student,
    evaluate_answer,
    generate_interview_question,
    generate_study_plan,
    get_analytics,
    get_student_memory
)


app = Flask(__name__)
CORS(app)
create_tables()


def json_row(row):
    return dict(row) if row else None


def require_student(student_id):
    conn = get_connection()
    row = conn.execute("SELECT id FROM students WHERE id = ?", (student_id,)).fetchone()
    conn.close()
    return row is not None


@app.route("/")
def home():
    return jsonify({"message": "Welcome to PrepMate AI!", "status": "Backend running successfully"})


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/register", methods=["POST"])
def register_student():
    data = request.get_json(silent=True) or {}
    fields = {
        "name": (data.get("name") or "").strip(),
        "target_company": (data.get("target_company") or "").strip(),
        "skill_level": (data.get("skill_level") or "").strip(),
        "preferred_language": (data.get("preferred_language") or "").strip(),
        "placement_goal": (data.get("placement_goal") or "").strip(),
        "interview_date": (data.get("interview_date") or "").strip()
    }
    missing = [key for key, value in fields.items() if not value]
    if missing:
        return jsonify({"error": "Missing required fields", "missing": missing}), 400
    if fields["skill_level"] not in {"Beginner", "Intermediate", "Advanced"}:
        return jsonify({"error": "Skill level must be Beginner, Intermediate or Advanced"}), 400

    existing_id = data.get("student_id")
    conn = get_connection()
    cursor = conn.cursor()
    if existing_id:
        row = cursor.execute("SELECT id FROM students WHERE id = ?", (existing_id,)).fetchone()
        if not row:
            conn.close()
            return jsonify({"error": "Student not found"}), 404
        cursor.execute("""
            UPDATE students SET name=?, target_company=?, skill_level=?, preferred_language=?,
            placement_goal=?, interview_date=? WHERE id=?
        """, (*fields.values(), existing_id))
        student_id = existing_id
    else:
        cursor.execute("""
            INSERT INTO students
            (name, target_company, skill_level, preferred_language, placement_goal, interview_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
        """, tuple(fields.values()))
        student_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"message": "Student profile saved successfully", "student_id": student_id}), 201


@app.route("/student/<int:student_id>")
def student_profile(student_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Student not found"}), 404
    return jsonify(json_row(row))


@app.route("/study-plan", methods=["POST"])
def study_plan():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    if not student_id:
        return jsonify({"error": "student_id is required"}), 400
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404
    return jsonify(generate_study_plan(
        student_id,
        data.get("target_company"),
        data.get("skill_level"),
        data.get("interview_date")
    ))


@app.route("/memory/<int:student_id>")
def student_memory(student_id):
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404
    return jsonify(get_student_memory(student_id))


@app.route("/adapt/<int:student_id>")
def adapt_plan(student_id):
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404
    return jsonify(adapt_learning_plan(student_id))


@app.route("/generate-question", methods=["POST"])
def generate_question():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    topic = (data.get("topic") or "").strip()
    difficulty = (data.get("difficulty") or data.get("skill_level") or "").strip()
    target_company = (data.get("target_company") or "").strip()
    if not student_id or not topic:
        return jsonify({"error": "student_id and topic are required"}), 400
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404
    conn = get_connection()
    profile = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    conn.close()
    difficulty = difficulty or (dict(profile)["skill_level"] if profile else "Beginner")
    target_company = target_company or (dict(profile)["target_company"] if profile else "")
    return jsonify({
        "topic": topic,
        "difficulty": difficulty,
        **generate_interview_question(student_id, topic, difficulty, target_company)
    })


@app.route("/evaluate-answer", methods=["POST"])
def evaluate_student_answer():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    topic = (data.get("topic") or "").strip()
    question = (data.get("question") or "").strip()
    answer = (data.get("answer") or "").strip()
    difficulty = (data.get("difficulty") or "").strip()
    if not all([student_id, topic, question, answer]):
        return jsonify({"error": "student_id, topic, question and answer are required"}), 400
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404

    evaluation = evaluate_answer(student_id, topic, question, answer)
    conn = get_connection()
    conn.execute("""
        INSERT INTO sessions
        (student_id, topic, question, answer, score, feedback, difficulty, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
    """, (
        student_id,
        topic,
        question,
        answer,
        evaluation["score"],
        str(evaluation),
        difficulty or "Adaptive"
    ))
    conn.commit()
    conn.close()

    return jsonify({
        "message": "Answer evaluated and practice session saved",
        "score": evaluation["score"],
        "evaluation": evaluation
    })


@app.route("/feedback", methods=["POST"])
def submit_feedback():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    category = (data.get("category") or "General").strip()
    comments = (data.get("comments") or "").strip()
    if not student_id or not comments:
        return jsonify({"error": "student_id and comments are required"}), 400
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404
    conn = get_connection()
    conn.execute("""
        INSERT INTO feedback (student_id, comments, category, created_at)
        VALUES (?, ?, ?, datetime('now'))
    """, (student_id, comments, category))
    conn.commit()
    conn.close()
    return jsonify({"message": "Feedback saved and will shape future preparation"})


@app.route("/analytics/<int:student_id>")
def analytics(student_id):
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404
    return jsonify(get_analytics(student_id))


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    message = (data.get("message") or "").strip()
    if not student_id or not message:
        return jsonify({"error": "student_id and message are required"}), 400
    if not require_student(student_id):
        return jsonify({"error": "Student not found"}), 404

    result = chat_with_student(student_id, message)
    conn = get_connection()
    conn.execute("INSERT INTO chat_history (student_id, role, message, created_at) VALUES (?, 'user', ?, datetime('now'))", (student_id, message))
    conn.execute("INSERT INTO chat_history (student_id, role, message, created_at) VALUES (?, 'assistant', ?, datetime('now'))", (student_id, result["response"]))
    conn.commit()
    conn.close()
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
