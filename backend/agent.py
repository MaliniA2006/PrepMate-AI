import json
import os
import re
import urllib.request

from dotenv import load_dotenv

from database import get_connection


load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


def _get_profile(student_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def _memory_rows(student_id, limit=20):
    conn = get_connection()
    sessions = [dict(row) for row in conn.execute(
        "SELECT * FROM sessions WHERE student_id = ? ORDER BY id DESC LIMIT ?",
        (student_id, limit)
    ).fetchall()]
    feedback = [dict(row) for row in conn.execute(
        "SELECT * FROM feedback WHERE student_id = ? ORDER BY id DESC",
        (student_id,)
    ).fetchall()]
    conn.close()
    return sessions, feedback


def ask_groq(prompt):
    if not GROQ_API_KEY:
        return None
    payload = json.dumps({
        "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.6
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def ask_gemini(prompt):
    if not GEMINI_API_KEY:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=prompt
        )
        return response.text
    except Exception:
        return None


def ask_ai(prompt):
    result = ask_groq(prompt)
    if result:
        return result, "groq"
    result = ask_gemini(prompt)
    if result:
        return result, "gemini"
    return None, "local"


def identify_weak_topics(student_id):
    sessions, _ = _memory_rows(student_id)
    topic_scores = {}
    for session in sessions:
        if session.get("score") is not None:
            topic_scores.setdefault(session["topic"], []).append(session["score"])
    weak = []
    strong = []
    averages = {}
    for topic, scores in topic_scores.items():
        average = round(sum(scores) / len(scores))
        averages[topic] = average
        if average < 60:
            weak.append(topic)
        elif average >= 75:
            strong.append(topic)
    return weak, strong, averages


def get_student_memory(student_id):
    profile = _get_profile(student_id)
    sessions, feedback = _memory_rows(student_id)
    weak, strong, topic_scores = identify_weak_topics(student_id)
    analytics = get_analytics(student_id)
    return {
        "profile": profile,
        "previous_sessions": sessions,
        "student_feedback": feedback,
        "weak_topics": weak,
        "strong_topics": strong,
        "topic_scores": topic_scores,
        "analytics": analytics
    }


def adapt_learning_plan(student_id):
    profile = _get_profile(student_id)
    sessions, feedback = _memory_rows(student_id)
    weak, strong, topic_scores = identify_weak_topics(student_id)
    feedback_text = " ".join((item.get("comments") or "").lower() for item in feedback)

    first = list(reversed(sessions))[:1]
    latest = sessions[:1]
    recent_topic = latest[0]["topic"] if latest else None
    recent_score = latest[0]["score"] if latest else None

    if recent_score is not None and recent_score >= 75:
        difficulty = "Advanced" if profile and profile.get("skill_level") == "Advanced" else "Intermediate"
        recommendation = f"Raise the difficulty and recheck {recent_topic or 'core concepts'}."
    elif weak:
        difficulty = "Beginner"
        recommendation = f"Repeat {weak[0]} with simpler explanations and guided examples."
    else:
        difficulty = profile.get("skill_level", "Beginner") if profile else "Beginner"
        recommendation = "Continue foundational practice and add timed interview questions."

    if "simpler" in feedback_text:
        recommendation += " Use step-by-step explanations."
    if "coding" in feedback_text:
        recommendation += " Include more coding questions."
    if "weak" in feedback_text:
        recommendation += " Prioritise weak topics."

    first_score = first[0]["score"] if first and first[0].get("score") is not None else None
    improvement = None
    if first_score is not None and recent_score is not None:
        improvement = recent_score - first_score

    return {
        "weak_topics": weak,
        "strong_topics": strong,
        "topic_scores": topic_scores,
        "recommended_difficulty": difficulty,
        "recommendation": recommendation,
        "comparison": {
            "first_session": {
                "topic": first[0]["topic"] if first else None,
                "score": first_score,
                "difficulty": first[0].get("difficulty") if first else None
            },
            "latest_session": {
                "topic": recent_topic,
                "score": recent_score,
                "difficulty": latest[0].get("difficulty") if latest else None
            },
            "improvement": improvement,
            "behaviour_change": (
                f"Difficulty is now {difficulty} based on the latest score and stored weak-topic analysis."
                if sessions else "No practice exists yet; start with a beginner baseline."
            )
        }
    }


def generate_study_plan(student_id, target_company=None, skill_level=None, interview_date=None):
    profile = _get_profile(student_id)
    if profile:
        target_company = target_company or profile.get("target_company")
        skill_level = skill_level or profile.get("skill_level")
        interview_date = interview_date or profile.get("interview_date")
        language = profile.get("preferred_language")
    else:
        language = None
    weak, strong, _ = identify_weak_topics(student_id)
    weak_topic = weak[0] if weak else ("OOP" if skill_level == "Beginner" else "System Design")
    adaptation = adapt_learning_plan(student_id)

    plan = [
        {"topic": "Programming Fundamentals", "task": f"Review core {language or 'programming'} concepts", "status": "in_progress", "priority": "high"},
        {"topic": weak_topic, "task": "Complete guided examples and one timed mock answer", "status": "pending", "priority": "high"},
        {"topic": "Data Structures", "task": "Practice arrays, strings and stack/queue problems", "status": "pending", "priority": "medium"},
        {"topic": "Database and SQL", "task": "Practice joins, indexing and normalisation", "status": "pending", "priority": "medium"},
        {"topic": "Behavioural Interview", "task": "Prepare STAR stories for team and conflict scenarios", "status": "pending", "priority": "medium"}
    ]

    conn = get_connection()
    conn.execute(
        "INSERT INTO study_plans (student_id, plan, created_at) VALUES (?, ?, datetime('now'))",
        (student_id, json.dumps(plan))
    )
    conn.commit()
    conn.close()

    return {
        "student_id": student_id,
        "target_company": target_company,
        "skill_level": skill_level,
        "preferred_language": language,
        "interview_date": interview_date,
        "weak_topics": weak,
        "strong_topics": strong,
        "adaptation": adaptation,
        "plan": plan
    }


QUESTION_BANK = {
    "Java OOP": [
        "Explain inheritance and polymorphism in Java with one small example.",
        "What is the difference between an abstract class and an interface in Java?",
        "How would you explain method overriding and method overloading?"
    ],
    "Data Structures": [
        "Explain the difference between a stack and a queue.",
        "How would you detect a cycle in a linked list?",
        "Compare arrays and linked lists."
    ],
    "Algorithms": [
        "Explain binary search and state its time complexity.",
        "How would you approach a problem that asks for the largest subarray sum?",
        "Compare breadth-first and depth-first search."
    ],
    "Database and SQL": [
        "What is the difference between INNER JOIN and LEFT JOIN?",
        "Explain database normalisation with an example.",
        "How do indexes improve query performance?"
    ],
    "Operating Systems": [
        "Explain the difference between a process and a thread.",
        "What is deadlock and what conditions can cause it?",
        "How does a page fault occur?"
    ],
    "Networking": [
        "Explain the difference between TCP and UDP.",
        "What happens when a browser requests a website?",
        "What are HTTP status codes?"
    ]
}


def generate_interview_question(student_id, topic, difficulty, target_company):
    profile = _get_profile(student_id)
    weak, _, _ = identify_weak_topics(student_id)
    sessions, feedback = _memory_rows(student_id)
    previous_questions = {row.get("question") for row in sessions if row.get("question")}
    feedback_text = " ".join((row.get("comments") or "").lower() for row in feedback)

    if topic in weak:
        difficulty = "Beginner"
    if "more coding" in feedback_text or "coding" in feedback_text:
        coding_note = " Include a coding-oriented prompt."
    else:
        coding_note = ""
    if "simpler" in feedback_text:
        difficulty = "Beginner"

    prompt = (
        f"Generate one {difficulty} interview question for a student targeting {target_company or 'campus placements'} "
        f"in the topic {topic}. Preferred language: {profile.get('preferred_language') if profile else 'not specified'}."
        f" Do not repeat any of these questions: {list(previous_questions)[-10:]}.{coding_note}"
        " Return only the question."
    )
    ai_result, source = ask_ai(prompt)
    if ai_result:
        question = ai_result.strip()
    else:
        options = QUESTION_BANK.get(topic, [
            f"Explain the core concepts of {topic} and give a practical example.",
            f"What is one common mistake in {topic} interviews and how would you avoid it?",
            f"How would you apply {topic} in a real placement task?"
        ])
        question = next((item for item in options if item not in previous_questions), options[0])
    return {"question": question, "source": source}


def _score_fallback(answer, topic):
    answer_length = len(answer.split())
    keyword_map = {
        "oop": ["class", "object", "inherit", "polymorph", "abstract", "interface"],
        "sql": ["join", "table", "database", "index", "normal"],
        "algorithm": ["complexity", "time", "space", "search", "sort"],
        "data structure": ["array", "stack", "queue", "linked", "tree"],
        "network": ["tcp", "udp", "http", "protocol", "packet"]
    }
    keywords = next((value for key, value in keyword_map.items() if key in topic.lower()), ["example", "concept", "why", "how"])
    hit_count = sum(1 for word in keywords if word in answer.lower())
    score = min(92, 20 + min(answer_length, 40) + hit_count * 8)
    if answer_length < 8:
        score = min(score, 35)
    return max(0, score)


def evaluate_answer(student_id, topic, question, answer):
    profile = _get_profile(student_id)
    prompt = (
        f"Act as a placement interview evaluator. Topic: {topic}. Question: {question}. "
        f"Student answer: {answer}. Student level: {profile.get('skill_level') if profile else 'Beginner'}.\n"
        "Return valid JSON with exactly these keys: score, strengths, missing, improved_answer, suggestions."
        " score must be an integer 0-100. strengths and missing should be arrays of strings,"
        " improved_answer should be a complete interview-ready response, and suggestions should be an array."
    )
    ai_result, source = ask_ai(prompt)
    if ai_result:
        try:
            cleaned = re.sub(r"^```(?:json)?|```$", "", ai_result.strip(), flags=re.I | re.M).strip()
            parsed = json.loads(cleaned)
            result = {
                "score": max(0, min(100, int(parsed.get("score", 0)))),
                "strengths": parsed.get("strengths", []),
                "missing": parsed.get("missing", []),
                "improved_answer": parsed.get("improved_answer", ""),
                "suggestions": parsed.get("suggestions", [])
            }
            result["source"] = source
            return result
        except Exception:
            pass

    score = _score_fallback(answer, topic)
    return {
        "score": score,
        "strengths": ["You attempted to answer in your own words."] if len(answer.split()) >= 8 else ["You identified the topic."],
        "missing": ["Add a concrete example and explain relevant trade-offs or key terms."],
        "improved_answer": f"A stronger interview answer about {topic} should define the concept, explain how it works, and include a practical example.",
        "suggestions": ["Structure the response as definition, mechanism, example, and conclusion."],
        "source": "local"
    }


def get_analytics(student_id):
    conn = get_connection()
    sessions = [dict(row) for row in conn.execute(
        "SELECT * FROM sessions WHERE student_id = ? ORDER BY id",
        (student_id,)
    ).fetchall()]
    conn.close()
    scores = [row["score"] for row in sessions if row.get("score") is not None]
    weak, strong, topic_scores = identify_weak_topics(student_id)
    return {
        "average_score": round(sum(scores) / len(scores)) if scores else 0,
        "total_sessions": len(sessions),
        "strong_topics": strong,
        "weak_topics": weak,
        "topic_scores": topic_scores,
        "recent_sessions": list(reversed(sessions))[:5],
        "progress": scores[-10:]
    }


def chat_with_student(student_id, message):
    profile = _get_profile(student_id)
    analytics = get_analytics(student_id)
    weak = analytics["weak_topics"]
    prompt = (
        f"You are PrepMate AI, a placement-preparation sidekick. Student: {profile.get('name') if profile else 'Student'}; "
        f"target: {profile.get('target_company') if profile else 'not specified'}; "
        f"level: {profile.get('skill_level') if profile else 'not specified'}; "
        f"language: {profile.get('preferred_language') if profile else 'not specified'}; "
        f"weak topics: {weak}; average score: {analytics['average_score']}. "
        f"The student asks: {message}. Answer clearly and ask one useful follow-up question when needed."
    )
    ai_result, source = ask_ai(prompt)
    if ai_result:
        return {"response": ai_result, "source": source}
    target = profile.get("target_company") if profile else "your target company"
    weak_text = weak[0] if weak else "a core placement topic"
    response = (
        f"For {target}, I recommend practising {weak_text} next. "
        "Start with the concept, explain it with an example, then solve a timed coding or interview question."
        " What topic would you like to work on first?"
    )
    return {"response": response, "source": "local"}
