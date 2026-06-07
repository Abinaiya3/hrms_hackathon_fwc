"""
gemini_ai.py — AI service layer for the HR system.

Uses:
  - sentence-transformers/all-MiniLM-L6-v2  → resume ↔ JD similarity
  - google/flan-t5-small                     → skill list extraction (best-effort)
  - Rule-based NLP engine                   → interview answer evaluation
    (avoids dependency on large LLMs while giving realistic, dynamic scores)
"""

import re
import json
import math

# ─── Lazy model holders ───────────────────────────────────────────────────────
_similarity_model = None
_nlp_pipeline = None


def _get_similarity_model():
    global _similarity_model
    if _similarity_model is None:
        print("[AI] Loading sentence-transformer model (all-MiniLM-L6-v2)...")
        try:
            from sentence_transformers import SentenceTransformer
            _similarity_model = SentenceTransformer('all-MiniLM-L6-v2')
            print("[AI] ✅ Similarity model loaded successfully.")
        except Exception as e:
            print(f"[AI] ❌ Failed to load similarity model: {e}")
            _similarity_model = "FAILED"
    return None if _similarity_model == "FAILED" else _similarity_model


def _get_nlp_pipeline():
    global _nlp_pipeline
    if _nlp_pipeline is None:
        print("[AI] Loading text-generation model (flan-t5-small)...")
        try:
            from transformers import pipeline
            _nlp_pipeline = pipeline(
                "text2text-generation",
                model="google/flan-t5-small",
                max_length=256
            )
            print("[AI] ✅ NLP pipeline loaded successfully.")
        except Exception as e:
            print(f"[AI] ❌ Failed to load NLP pipeline: {e}")
            _nlp_pipeline = "FAILED"
    return None if _nlp_pipeline == "FAILED" else _nlp_pipeline


# ─── Skill extraction ─────────────────────────────────────────────────────────

TECH_SKILLS_KEYWORDS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "go",
    "rust", "swift", "kotlin", "php", "r", "scala", "matlab",
    "sql", "mysql", "postgresql", "mongodb", "redis", "sqlite", "oracle",
    "react", "angular", "vue", "django", "flask", "fastapi", "spring",
    "node.js", "express", "laravel", "rails", "asp.net",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
    "linux", "git", "github", "gitlab", "ci/cd", "jenkins", "github actions",
    "machine learning", "deep learning", "nlp", "pytorch", "tensorflow",
    "keras", "scikit-learn", "pandas", "numpy", "opencv",
    "html", "css", "rest api", "graphql", "microservices", "agile", "scrum",
    "excel", "power bi", "tableau", "data analysis", "etl",
    "networking", "tcp/ip", "security", "penetration testing",
    "android", "ios", "flutter", "react native",
]


def _keyword_extract_skills(text: str) -> list:
    text_lower = text.lower()
    found = [s for s in TECH_SKILLS_KEYWORDS if s in text_lower]
    print(f"[AI] 🔍 Keyword extraction found {len(found)} skills: {found[:10]}{'...' if len(found) > 10 else ''}")
    return found


def _llm_extract_skills(text: str) -> list:
    pipe = _get_nlp_pipeline()
    if pipe is None:
        print("[AI] ⚠️  NLP pipeline unavailable, skipping LLM skill extraction.")
        return []
    prompt = f"List the technical skills mentioned in this text as a comma separated list:\n\n{text[:1200]}"
    try:
        print("[AI] 🤖 Running LLM skill extraction...")
        res = pipe(prompt)
        raw = res[0]['generated_text']
        print(f"[AI] 🤖 LLM raw output: {raw[:200]}")
        skills = [s.strip().lower() for s in raw.split(',') if len(s.strip()) > 1]
        return skills
    except Exception as e:
        print(f"[AI] ⚠️  LLM extraction error: {e}")
        return []


def extract_skills(text: str) -> list:
    kw = _keyword_extract_skills(text)
    llm = _llm_extract_skills(text)
    combined = list(dict.fromkeys(kw + llm))
    print(f"[AI] Combined skill list ({len(combined)} total): {combined[:15]}")
    return combined


# ─── Resume evaluation ────────────────────────────────────────────────────────

def _remap_score(raw_cosine: float) -> float:
    low, high = 0.15, 0.90
    clamped = max(low, min(high, raw_cosine))
    return round((clamped - low) / (high - low) * 100, 1)


def evaluate_resume(job_description: str, resume_text: str) -> dict:
    print("\n" + "=" * 60)
    print("[AI] ▶️  Starting resume evaluation...")
    print(f"[AI]    JD length   : {len(job_description)} chars")
    print(f"[AI]    Resume length: {len(resume_text)} chars")

    if not job_description.strip() or not resume_text.strip():
        print("[AI] ❌ Empty JD or resume text received — returning score 0.")
        return {"resume_score": 0, "matched_skills": [], "missing_skills": [], "summary": "Empty input."}

    model = _get_similarity_model()
    if model is None:
        print("[AI] ❌ Similarity model not available — returning score 0.")
        return {"resume_score": 0, "matched_skills": [], "missing_skills": [],
                "summary": "Similarity model failed to load."}

    try:
        print("[AI] ⚙️  Encoding JD and Resume with all-MiniLM-L6-v2...")
        from sentence_transformers import util
        jd_emb  = model.encode(job_description, convert_to_tensor=True)
        res_emb = model.encode(resume_text,     convert_to_tensor=True)
        raw_score = float(util.cos_sim(jd_emb, res_emb)[0][0])
        print(f"[AI] 📊 Raw cosine similarity: {raw_score:.4f}")

        resume_score = _remap_score(raw_score)
        print(f"[AI] 📊 Remapped score (0–100): {resume_score}")

        print("[AI] 🛠️  Extracting skills from JD...")
        jd_skills = extract_skills(job_description)
        print("[AI] 🛠️  Extracting skills from Resume...")
        res_skills = extract_skills(resume_text)

        matched = list(set(jd_skills) & set(res_skills))
        missing = list(set(jd_skills) - set(res_skills))
        print(f"[AI] ✅ Matched ({len(matched)}): {matched}")
        print(f"[AI] ❌ Missing ({len(missing)}): {missing[:10]}")

        summary = (f"Similarity score: {resume_score}%. "
                   f"{len(matched)} matching skills found. "
                   f"{len(missing)} required skills missing.")
        print(f"[AI] 📋 {summary}")
        print("=" * 60 + "\n")

        return {"resume_score": resume_score, "matched_skills": matched,
                "missing_skills": missing, "summary": summary}

    except Exception as e:
        import traceback
        print("[AI] ❌ Exception during evaluate_resume:")
        traceback.print_exc()
        return {"resume_score": 0, "matched_skills": [], "missing_skills": [],
                "summary": f"Evaluation error: {str(e)}"}


# ─── Interview question generation ────────────────────────────────────────────

def generate_interview_questions(job_description: str, resume_text: str) -> list:
    """
    Generates 6 personalised interview questions:
      Q1  — Always: "Tell me about yourself"  (icebreaker + communication check)
      Q2  — Role & motivation
      Q3-5 — Skill-specific deep-dives based on JD + resume keywords
      Q6  — Career / situational
    """
    print("[AI] ▶️  Generating personalised interview questions...")
    print(f"[AI]    JD snippet  : {job_description[:120].strip()!r}")
    print(f"[AI]    Resume snip : {resume_text[:120].strip()!r}")

    # Extract skills to personalise questions
    jd_skills     = _keyword_extract_skills(job_description)
    resume_skills = _keyword_extract_skills(resume_text)
    overlap       = list(set(jd_skills) & set(resume_skills))
    jd_only       = list(set(jd_skills) - set(resume_skills))

    print(f"[AI]    Overlapping skills : {overlap[:8]}")
    print(f"[AI]    JD-only skills     : {jd_only[:5]}")

    # Q1 — always fixed icebreaker
    q1 = "Please tell me about yourself — your background, experience, and what brought you to apply for this role."

    # Q2 — role motivation
    job_snippet = job_description[:200].strip().split('\n')[0][:80]
    q2 = f"What specifically about this role interests you, and why do you feel you are a strong fit for it?"

    # Q3 — deepdive into a matched skill from resume
    if overlap:
        skill = overlap[0]
        q3 = (f"Your resume mentions {skill}. Can you walk me through a project or task where you used {skill} "
              f"in depth, including the challenges you faced and how you overcame them?")
    elif resume_skills:
        skill = resume_skills[0]
        q3 = (f"Can you describe a project where you applied {skill}? "
              f"What was the problem, what did you do, and what was the outcome?")
    else:
        q3 = ("Describe a technically challenging project you worked on. "
              "What technologies did you use and what was the result?")

    # Q4 — second technical skill or JD gap
    if len(overlap) >= 2:
        skill2 = overlap[1]
        q4 = (f"How proficient are you with {skill2}? Give me a concrete example of using it in a real-world scenario.")
    elif jd_only:
        skill2 = jd_only[0]
        q4 = (f"This role requires strong knowledge of {skill2}. "
              f"What is your experience with it, and how quickly do you think you could get up to speed if needed?")
    else:
        q4 = ("Describe a situation where you had to quickly learn a new technology or tool to complete a project. "
              "What was your approach?")

    # Q5 — behavioural / problem-solving
    q5 = ("Tell me about a time you faced a conflict or disagreement within your team. "
          "How did you handle it and what was the outcome?")

    # Q6 — career / future
    q6 = "Where do you see yourself professionally in the next 3 to 5 years, and how does this role align with that vision?"

    # Q7 — extra resume question
    if len(resume_skills) >= 2:
        extra_skill = resume_skills[1]
        q7 = f"I also noticed your experience with {extra_skill}. Can you tell me more about how you have used it and what you learned from it?"
    else:
        q7 = "Can you share an experience where you went above and beyond your standard duties to ensure a project was successful?"

    questions = [q1, q2, q3, q4, q5, q6, q7]
    print(f"[AI] ✅ Generated {len(questions)} questions:")
    for i, q in enumerate(questions, 1):
        print(f"[AI]    Q{i}: {q[:90]}...")
    return questions


# ─── Interview evaluation (NLP-based, realistic scoring) ─────────────────────

# Words that indicate depth of knowledge / good communication
_DEPTH_WORDS = {
    "because", "therefore", "however", "although", "specifically", "implemented",
    "developed", "designed", "optimised", "analyzed", "resolved", "improved",
    "achieved", "resulted", "led", "managed", "collaborated", "integrated",
    "deployed", "automated", "reduced", "increased", "built", "created",
    "measured", "tested", "documented", "reviewed", "delivered",
}

# Words that indicate shallow / evasive answers
_SHALLOW_WORDS = {
    "idk", "i don't know", "not sure", "maybe", "probably", "i guess",
    "kind of", "sort of", "i think so", "whatever", "nothing",
}


def _score_single_answer(question: str, answer: str, resume_skills: list) -> dict:
    """
    Returns a dict with numeric sub-scores for one Q&A pair.
    All scores are 0–100.
    """
    answer = (answer or "").strip()
    q_lower = question.lower()
    a_lower = answer.lower()

    print(f"[AI]    Scoring answer ({len(answer)} chars): {answer[:80]!r}...")

    # ── 1. Length / effort score ─────────────────────────────────────────
    word_count = len(answer.split())
    if word_count < 5:
        length_score = 5       # almost no response
    elif word_count < 15:
        length_score = 25      # very short
    elif word_count < 40:
        length_score = 50      # brief
    elif word_count < 80:
        length_score = 70      # decent
    elif word_count < 150:
        length_score = 85      # good
    else:
        length_score = 95      # thorough

    print(f"[AI]      words={word_count}  length_score={length_score}")

    # ── 2. Shallow / evasive penalty ────────────────────────────────────
    shallow_penalty = sum(15 for phrase in _SHALLOW_WORDS if phrase in a_lower)
    shallow_penalty = min(shallow_penalty, 60)

    # ── 3. Depth / specificity bonus ────────────────────────────────────
    depth_bonus = sum(4 for w in _DEPTH_WORDS if w in a_lower)
    depth_bonus = min(depth_bonus, 30)

    # ── 4. Technical keyword relevance (for technical questions) ─────────
    tech_hit = sum(1 for s in resume_skills if s in a_lower)
    tech_score = min(tech_hit * 15, 60) + 30   # base 30, +15 per tech term, max 90

    print(f"[AI]      shallow_penalty={shallow_penalty}  depth_bonus={depth_bonus}  tech_hits={tech_hit} tech_score={tech_score}")

    # ── 5. Classify question type ────────────────────────────────────────
    is_technical = any(kw in q_lower for kw in [
        "skill", "technology", "tool", "project", "implement", "develop",
        "build", "experience with", "proficient", "python", "java", "sql",
        "docker", "cloud", "api", "framework", "algorithm",
    ] + resume_skills[:10])

    is_intro = "tell me about yourself" in q_lower or "background" in q_lower

    # ── 6. Communication score ───────────────────────────────────────────
    # For intro / behavioural questions, length + depth + no-shallow matters most
    comm_raw = length_score + depth_bonus - shallow_penalty
    comm_score = max(0, min(100, comm_raw))

    # ── 7. Technical score ───────────────────────────────────────────────
    if is_technical:
        tech_raw = (length_score * 0.3) + (tech_score * 0.5) + (depth_bonus * 0.6) - shallow_penalty
    else:
        # Non-technical questions still get a partial technical credit
        tech_raw = (length_score * 0.2) + (depth_bonus * 0.5) - (shallow_penalty * 0.5)

    tech_score_final = max(0, min(100, tech_raw))

    print(f"[AI]      comm_score={comm_score:.1f}  tech_score={tech_score_final:.1f}")

    return {
        "comm_score": comm_score,
        "tech_score": tech_score_final,
        "word_count": word_count,
        "is_technical": is_technical,
        "is_intro": is_intro,
    }


def evaluate_interview(qa_pairs: list, resume_text: str = "") -> dict:
    """
    Analyse all Q&A pairs and produce realistic interview scores.
    """
    print("\n" + "=" * 60)
    print(f"[AI] ▶️  Evaluating interview — {len(qa_pairs)} Q&A pair(s)")

    if not qa_pairs:
        print("[AI] ❌ No Q&A pairs to evaluate.")
        return {"technical_score": 0, "communication_score": 0,
                "overall_score": 0, "feedback": "No answers recorded."}

    resume_skills = _keyword_extract_skills(resume_text) if resume_text else []
    print(f"[AI]    Resume skills available for scoring: {resume_skills[:10]}")

    all_comm  = []
    all_tech  = []
    warnings  = []

    for i, pair in enumerate(qa_pairs, 1):
        question = pair.get("question", "")
        answer   = pair.get("answer", "") or ""
        print(f"\n[AI] --- Q{i} ---")
        print(f"[AI]    Q: {question[:100]!r}")

        scores = _score_single_answer(question, answer, resume_skills)
        all_comm.append(scores["comm_score"])
        all_tech.append(scores["tech_score"])

        # Flag problem answers
        if scores["word_count"] < 10:
            warnings.append(f"Q{i}: Very short answer ({scores['word_count']} words).")
        if not answer.strip():
            warnings.append(f"Q{i}: No answer provided.")

    # Weighted aggregation — intro question is weighted lower for tech score
    tech_avg  = round(sum(all_tech) / len(all_tech), 1)
    comm_avg  = round(sum(all_comm) / len(all_comm), 1)
    overall   = round((tech_avg * 0.5 + comm_avg * 0.5), 1)

    print(f"\n[AI] 📊 Raw averages  — Tech: {tech_avg}  Comm: {comm_avg}  Overall: {overall}")

    # Warnings from shallow answers further penalise overall
    penalty = len(warnings) * 3
    overall = max(0, overall - penalty)
    tech_avg = max(0, tech_avg - penalty)
    comm_avg = max(0, comm_avg - penalty)
    print(f"[AI] 📊 After penalties ({len(warnings)} warnings, -{penalty} pts each) — Tech: {tech_avg}  Comm: {comm_avg}  Overall: {overall}")

    # Narrative feedback
    feedback_parts = []
    if overall >= 80:
        feedback_parts.append("Strong overall performance with clear, detailed answers.")
    elif overall >= 60:
        feedback_parts.append("Good performance with reasonable depth in most answers.")
    elif overall >= 40:
        feedback_parts.append("Average performance; some answers lacked detail or specificity.")
    else:
        feedback_parts.append("Below-average performance; answers were often too brief or vague.")

    if tech_avg >= 70:
        feedback_parts.append("Demonstrated solid technical knowledge.")
    elif tech_avg >= 45:
        feedback_parts.append("Showed partial technical knowledge; some gaps noticed.")
    else:
        feedback_parts.append("Limited technical depth observed in responses.")

    if comm_avg >= 70:
        feedback_parts.append("Communicated clearly and structured answers well.")
    elif comm_avg >= 45:
        feedback_parts.append("Communication was acceptable but could be more structured.")
    else:
        feedback_parts.append("Communication was unclear or responses were too short.")

    if warnings:
        feedback_parts.append("Note: " + " ".join(warnings))

    feedback = " ".join(feedback_parts)
    print(f"[AI] 📋 Feedback: {feedback}")
    print("=" * 60 + "\n")

    return {
        "technical_score":     tech_avg,
        "communication_score": comm_avg,
        "overall_score":       overall,
        "feedback":            feedback,
    }


# ─── Default questions (fallback only) ───────────────────────────────────────

def _default_questions() -> list:
    return [
        "Please tell me about yourself — your background, experience, and what brought you to apply for this role.",
        "What specific skills and experiences make you a strong fit for this position?",
        "Describe a challenging technical project you worked on and how you resolved issues.",
        "How do you approach learning new technologies or tools on the job?",
        "Tell me about a time you faced a conflict within your team and how you handled it.",
        "Where do you see yourself professionally in the next 3 to 5 years?",
    ]
