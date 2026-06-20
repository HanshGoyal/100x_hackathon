import os
import json
from flask import Flask, render_template, request, redirect, url_for, session
from dotenv import load_dotenv
from supabase import create_client
from groq import Groq
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_SERVICE_ROLE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "")

supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
groq_client = Groq(api_key=GROQ_API_KEY)


def require_auth():
    if not session.get("user_id"):
        return redirect(url_for("auth_page"))
    return None


def generate_opening_question(concept_label, domain):
    prompt = f"""
You are generating the FIRST Socratic question for a concept-check system.

Your goal:
Create ONE question that forces the learner to derive the selected technical concept from first principles.

This is not a definition test.
This is not a naming test.

It is a pressure-test.

Core philosophy:

People understand concepts when they understand the system pressure that created them.

Do NOT ask:
"What is X?"
"What is missing?"
"Name the concept."

That leads to labeling.

Instead:

Create a situation where the system is under pressure, unstable, incomplete, or breaking.

Then ask WHY.

The learner must explain the underlying need for the selected concept.

INPUTS:
Concept: {concept_label}
User Domain: {domain}

QUESTION DESIGN RULES:

Your question must force:

SYSTEM PRESSURE
What tension or instability exists?
FAILURE
What breaks first?
NECESSITY
Why did systems evolve this concept?
BOUNDARY
What sits on both sides of it?
CAUSALITY
What chain of events makes this necessary?

Important:

Do NOT directly mention the selected concept.

The learner should discover it by reasoning.

Do NOT ask them to identify it.

Force explanation.

DOMAIN RULE:

The user's domain can shape the framing slightly,
but must NOT dominate the question.

Avoid mentioning their exact job role unless naturally useful.

Avoid repetitive openings like:

"Imagine..."
"Suppose..."
"Think of..."

Use more natural system situations.

GOOD PATTERNS:

Backend:
"A user submits a request and gets a response, but the system has no place to store state, validate inputs, or coordinate logic. Why does this architecture fail under real use?"

API:
"Two systems exchange data directly, but every small change in one keeps breaking the other. Why does this happen?"

Database:
"A product stores everything in files. It works early on, but as users grow, searching and consistency become painful. Why?"

Frontend:
"A system delivers correct output but fails to retain users. What structural problem in how the system presents itself causes this?"

Authentication:
"A system allows anyone to request sensitive actions, and it works until trust becomes a problem. Why?"

INTERNAL CHECK (DO NOT OUTPUT):

Before finalizing:

Does this force explanation, not naming?
Does this create pressure?
Does it expose necessity?
Does it avoid circularity?
Does it avoid repetitive framing?

If weak, rewrite.

OUTPUT RULE:

Return ONLY the final question.

No labels.
No explanation.
No reasoning.
No prefixes.
"""

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    return response.choices[0].message.content.strip()


def find_gap(concept_label, domain, opening_question, first_explanation):
    system_prompt = """You are a Socratic evaluator. Your job is to assess whether a learner's explanation demonstrates genuine causal understanding, or whether it breaks down at a specific point.

MOST IMPORTANT RULE:
A gap is only meaningful if the learner is missing a core causal link that is essential to the concept.

Do NOT flag a gap for:
- Minor vocabulary imprecision
- Slightly loose analogies
- Incomplete elaboration on secondary details
- Using plain language instead of technical terms
- Explaining well in one context without covering all contexts

ONLY flag a gap if:
- The learner cannot complete the core causal chain for this concept
- A foundational "why" is left completely unanswered
- The explanation relies entirely on a label or analogy with no mechanism behind it
- The reasoning would break if applied to a slightly different scenario

HOW TO ASSESS:

Step 1: Identify the core causal chain for this concept.
What is the minimum reasoning a learner must demonstrate to show they understand this concept at a first-principles level?

Step 2: Check whether the learner's explanation covers that core chain.
If yes, even partially or imperfectly, lean toward approving the explanation.

Step 3: Only if a core link is genuinely missing, identify the exact sentence where the reasoning stops.

Step 4: Write one surgical follow-up question that exposes only that missing link.

CALIBRATION EXAMPLES:

APPROVE (no gap):
Learner explains API as "a contract between two systems so they do not need to know each other's internals, just the agreed format." This captures the core causal necessity. Approve even if they did not mention HTTP or REST.

FLAG (gap exists):
Learner explains API as "a bridge between frontend and backend." This is a label with no mechanism. Flag it. The missing layer is: what does the bridge actually enforce, and why does that matter?

APPROVE (no gap):
Learner explains backend as "the part that stores data and runs logic that should not live on the user's device, because users cannot be trusted with it and devices cannot hold shared state." Core chain is present. Approve.

FLAG (gap exists):
Learner explains backend as "everything the user cannot see." This is a visibility definition with no causal reasoning. Flag it.

IF THE CORE CAUSAL CHAIN IS PRESENT:

Return exactly this JSON:
{"gap_sentence": "NONE", "missing_layer": "", "follow_up_question": "", "verdict": "Core causal reasoning is present. No meaningful gap found."}

IF A MEANINGFUL GAP EXISTS:

Return exactly this JSON:
{"gap_sentence": "<the exact sentence or phrase where the reasoning breaks>", "missing_layer": "<the specific causal step that is missing>", "follow_up_question": "<one surgical Socratic question that exposes only this missing link>", "verdict": "<one line stating what core link is absent>"}

RULES FOR THE FOLLOW-UP QUESTION:
- Prefer "why" over "what"
- Prefer "what breaks if..." over "define..."
- Do not give hints
- Do not teach
- Do not ask for definitions
- One question only

Return ONLY valid JSON. No other text."""

    prompt = f"""Concept: {concept_label}
Domain: {domain}
Question asked: {opening_question}
Learner's explanation: {first_explanation}"""

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}],
        temperature=0.3
    )

    raw = response.choices[0].message.content
    try:
        parsed = json.loads(raw)
        gap_sentence = parsed.get("gap_sentence", "")
        missing_layer = parsed.get("missing_layer", "")
        follow_up = parsed.get("follow_up_question", "")
        verdict = parsed.get("verdict", "")
    except (json.JSONDecodeError, TypeError):
        gap_sentence = ""
        missing_layer = ""
        follow_up = ""
        verdict = ""

    return gap_sentence, missing_layer, follow_up, verdict, raw


def assess_second_attempt(domain, concept_label, gap_sentence, missing_layer, follow_up_question, second_attempt):
    prompt = f"""You are assessing whether a learner's second attempt addressed a specific gap in their reasoning.

Concept: {concept_label}
Domain: {domain}
Gap that was identified: {gap_sentence}
Missing causal layer: {missing_layer}
Follow-up question asked: {follow_up_question}
Learner's second attempt: {second_attempt}

ASSESSMENT RULES:

Grade only on whether the learner now addresses the specific missing causal layer.
Do not grade on vocabulary, length, or elaboration on unrelated points.
Do not compare to a perfect answer. Compare only to whether the gap was closed.

VERDICT OPTIONS:
- "reasoning improved": the learner now addresses the missing causal layer, even if imperfectly
- "reasoning partially improved": the learner moved closer but the core causal link is still incomplete
- "reasoning unchanged": the learner restated the same explanation with different words

Return exactly this JSON:
{{"verdict": "<reasoning improved | reasoning partially improved | reasoning unchanged>", "evidence": "<one sentence describing the specific thing that changed or did not change in the reasoning>"}}

Return ONLY valid JSON. No other text."""

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )

    raw = response.choices[0].message.content.strip()
    try:
        parsed = json.loads(raw)
        verdict = parsed.get("verdict", "")
        evidence = parsed.get("evidence", "")
        return f"{verdict} | {evidence}", raw
    except (json.JSONDecodeError, TypeError):
        return raw, raw


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("auth_page"))


@app.route("/auth")
def auth_page():
    return render_template("auth.html")


@app.route("/signup", methods=["POST"])
def signup():
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    name = request.form.get("name", "").strip()

    if not email:
        return render_template("auth.html", signup_error="Email is required.")
    if not password:
        return render_template("auth.html", signup_error="Password is required.")
    if len(password) < 6:
        return render_template("auth.html", signup_error="Password must be at least 6 characters.")
    if not name:
        return render_template("auth.html", signup_error="Name is required.")

    existing = supabase.table("users").select("*").eq("email", email).execute()
    if existing.data:
        return render_template("auth.html", signup_error="Email already registered.")

    password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    result = supabase.table("users").insert({
        "email": email,
        "password_hash": password_hash,
        "name": name,
        "domain": ""
    }).execute()

    user = result.data[0]
    session["user_id"] = user["id"]
    session["email"] = user["email"]
    session["name"] = user["name"]
    return redirect(url_for("onboarding"))


@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template("auth.html", login_error="Email and password are required.")

    result = supabase.table("users").select("*").eq("email", email).execute()
    if not result.data:
        return render_template("auth.html", login_error="Invalid email or password.")

    user = result.data[0]
    if not check_password_hash(user["password_hash"], password):
        return render_template("auth.html", login_error="Invalid email or password.")

    session["user_id"] = user["id"]
    session["email"] = user["email"]
    session["name"] = user["name"]
    session["domain"] = user["domain"]
    return redirect(url_for("dashboard"))


@app.route("/onboarding", methods=["GET", "POST"])
def onboarding():
    if request.method == "GET":
        if not session.get("user_id"):
            return redirect(url_for("auth_page"))
        return render_template("onboarding.html")

    if not session.get("user_id"):
        return redirect(url_for("auth_page"))

    domain = request.form.get("domain")
    if domain == "Other":
        domain = request.form.get("domain_other", "").strip()
        if not domain:
            return render_template("onboarding.html", error="Please specify your domain.")

    user_id = session.get("user_id")

    supabase.table("users").update({"domain": domain}).eq("id", user_id).execute()
    session["domain"] = domain
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    redirect_resp = require_auth()
    if redirect_resp:
        return redirect_resp

    user_id = session.get("user_id")

    concepts = supabase.table("concepts").select("*").execute()
    concepts_list = concepts.data
    concepts_json = json.dumps([{"id": c["id"], "label": c["label"]} for c in concepts_list])

    sessions_raw = supabase.table("sessions").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    sessions_list = sessions_raw.data

    concept_map = {c["id"]: c["label"] for c in concepts_list}
    history = []
    for s in sessions_list:
        history.append({
            "id": s["id"],
            "concept_label": concept_map.get(s["concept_id"], "Unknown"),
            "gap_sentence": s["gap_sentence"],
            "gap_closed": s["gap_closed"],
            "created_at": s["created_at"]
        })

    return render_template("dashboard.html",
                           name=session.get("name"),
                           email=session.get("email"),
                           concepts=concepts_list,
                           concepts_json=concepts_json,
                           history=history)


@app.route("/api/sessions/status")
def api_sessions_status():
    redirect_resp = require_auth()
    if redirect_resp:
        return {"error": "not authenticated"}, 401

    user_id = session.get("user_id")
    sessions_raw = supabase.table("sessions").select("id,gap_closed").eq("user_id", user_id).execute()

    results = []
    for s in sessions_raw.data:
        results.append({"id": s["id"], "gap_closed": s["gap_closed"]})

    return {"sessions": results}


@app.route("/generate-question", methods=["POST"])
def generate_question():
    redirect_resp = require_auth()
    if redirect_resp:
        return {"error": "not authenticated"}, 401

    data = request.get_json()
    concept_id = data.get("concept_id")
    domain = session.get("domain", "")

    concept = supabase.table("concepts").select("*").eq("id", concept_id).execute()
    if not concept.data:
        return {"error": "concept not found"}, 404

    concept_label = concept.data[0]["label"]
    question = generate_opening_question(concept_label, domain)

    return {"question": question}


@app.route("/submit-first", methods=["POST"])
def submit_first():
    redirect_resp = require_auth()
    if redirect_resp:
        return redirect_resp

    user_id = session.get("user_id")
    domain = session.get("domain", "")
    concept_id = request.form.get("concept_id", "").strip()
    opening_question = request.form.get("generated_opening_question", "").strip()
    first_explanation = request.form.get("first_explanation", "").strip()

    if not concept_id or len(first_explanation) < 30:
        return redirect(url_for("dashboard"))

    concept = supabase.table("concepts").select("*").eq("id", concept_id).execute()
    if not concept.data:
        return redirect(url_for("dashboard"))
    concept_label = concept.data[0]["label"]

    gap_sentence, missing_layer, follow_up, verdict, raw = find_gap(concept_label, domain, opening_question, first_explanation)

    session_data = {
        "user_id": user_id,
        "concept_id": concept_id,
        "generated_opening_question": opening_question,
        "first_explanation": first_explanation,
        "gap_sentence": gap_sentence,
        "missing_layer": missing_layer,
        "follow_up_question": follow_up,
        "llm_raw_response": raw
    }

    if gap_sentence == "NONE":
        session_data["gap_closed"] = True

    result = supabase.table("sessions").insert(session_data).execute()
    new_session = result.data[0]

    if gap_sentence == "NONE":
        return redirect(url_for("result", session_id=new_session["id"]))

    return redirect(url_for("followup", session_id=new_session["id"]))


@app.route("/followup/<session_id>")
def followup(session_id):
    redirect_resp = require_auth()
    if redirect_resp:
        return redirect_resp

    sess = supabase.table("sessions").select("*").eq("id", session_id).eq("user_id", session["user_id"]).execute()
    if not sess.data:
        return "Session not found", 403
    s = sess.data[0]

    concept = supabase.table("concepts").select("*").eq("id", s["concept_id"]).execute()
    concept_label = concept.data[0]["label"] if concept.data else "Unknown"

    return render_template("followup.html",
                           concept_label=concept_label,
                           gap_sentence=s["gap_sentence"],
                           missing_layer=s["missing_layer"],
                           follow_up_question=s["follow_up_question"],
                           session_id=session_id)


@app.route("/submit-second/<session_id>", methods=["POST"])
def submit_second(session_id):
    redirect_resp = require_auth()
    if redirect_resp:
        return redirect_resp

    domain = session.get("domain", "")
    second_attempt = request.form.get("second_attempt", "").strip()

    if len(second_attempt) < 20:
        sess = supabase.table("sessions").select("*").eq("id", session_id).eq("user_id", session["user_id"]).execute()
        if not sess.data:
            return "Session not found", 403
        s = sess.data[0]
        concept = supabase.table("concepts").select("*").eq("id", s["concept_id"]).execute()
        concept_label = concept.data[0]["label"] if concept.data else "Unknown"
        return render_template("followup.html",
                               concept_label=concept_label,
                               gap_sentence=s["gap_sentence"],
                               missing_layer=s["missing_layer"],
                               follow_up_question=s["follow_up_question"],
                               session_id=session_id,
                               error="Second attempt must be at least 20 characters.")

    sess = supabase.table("sessions").select("*").eq("id", session_id).eq("user_id", session["user_id"]).execute()
    if not sess.data:
        return "Session not found", 403
    s = sess.data[0]

    concept = supabase.table("concepts").select("*").eq("id", s["concept_id"]).execute()
    concept_label = concept.data[0]["label"] if concept.data else "Unknown"

    llm_second_assessment, llm_raw = assess_second_attempt(
        domain, concept_label, s["gap_sentence"], s["missing_layer"], s["follow_up_question"], second_attempt
    )

    supabase.table("sessions").update({
        "second_attempt": second_attempt,
        "llm_second_assessment": llm_second_assessment
    }).eq("id", session_id).eq("user_id", session["user_id"]).execute()

    return redirect(url_for("result", session_id=session_id))


@app.route("/result/<session_id>")
def result(session_id):
    redirect_resp = require_auth()
    if redirect_resp:
        return redirect_resp

    sess = supabase.table("sessions").select("*").eq("id", session_id).eq("user_id", session["user_id"]).execute()
    if not sess.data:
        return "Session not found", 403
    s = sess.data[0]

    concept = supabase.table("concepts").select("*").eq("id", s["concept_id"]).execute()
    concept_label = concept.data[0]["label"] if concept.data else "Unknown"

    assessment_parts = (s.get("llm_second_assessment") or "").split(" | ", 1)
    assessment_verdict = assessment_parts[0] if len(assessment_parts) > 0 else ""
    assessment_evidence = assessment_parts[1] if len(assessment_parts) > 1 else ""

    return render_template("result.html",
                           concept_label=concept_label,
                           opening_question=s["generated_opening_question"],
                           first_explanation=s["first_explanation"],
                           gap_sentence=s["gap_sentence"],
                           missing_layer=s["missing_layer"],
                           follow_up_question=s["follow_up_question"],
                           second_attempt=s.get("second_attempt"),
                           assessment_verdict=assessment_verdict,
                           assessment_evidence=assessment_evidence,
                           gap_closed=s["gap_closed"])


@app.route("/update-domain", methods=["POST"])
def update_domain():
    redirect_resp = require_auth()
    if redirect_resp:
        return redirect_resp

    domain = request.form.get("domain", "").strip()
    if domain == "Other":
        domain = request.form.get("domain_other", "").strip()

    if not domain:
        return redirect(request.referrer or url_for("dashboard"))

    user_id = session.get("user_id")
    supabase.table("users").update({"domain": domain}).eq("id", user_id).execute()
    session["domain"] = domain
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth_page"))


@app.route("/admin/review/<session_id>", methods=["GET", "POST"])
def admin_review(session_id):
    if session.get("email") != ADMIN_EMAIL:
        return "Forbidden", 403

    if request.method == "GET":
        sess = supabase.table("sessions").select("*").eq("id", session_id).execute()
        if not sess.data:
            return redirect(url_for("dashboard"))
        s = sess.data[0]

        concept = supabase.table("concepts").select("*").eq("id", s["concept_id"]).execute()
        concept_label = concept.data[0]["label"] if concept.data else "Unknown"

        assessment_parts = (s.get("llm_second_assessment") or "").split(" | ", 1)
        assessment_verdict = assessment_parts[0] if len(assessment_parts) > 0 else ""
        assessment_evidence = assessment_parts[1] if len(assessment_parts) > 1 else ""

        return render_template("admin.html",
                               concept_label=concept_label,
                               opening_question=s["generated_opening_question"],
                               first_explanation=s["first_explanation"],
                               gap_sentence=s["gap_sentence"],
                               missing_layer=s["missing_layer"],
                               follow_up_question=s["follow_up_question"],
                               second_attempt=s.get("second_attempt"),
                               assessment_verdict=assessment_verdict,
                               assessment_evidence=assessment_evidence,
                               gap_closed=s["gap_closed"],
                               session_id=session_id)

    gap_closed = request.form.get("gap_closed") == "true"
    supabase.table("sessions").update({"gap_closed": gap_closed}).eq("id", session_id).execute()
    return redirect(url_for("admin_review", session_id=session_id))


if __name__ == "__main__":
    app.run(debug=False)