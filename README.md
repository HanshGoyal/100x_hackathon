# Concept Check

A Socratic concept-checking tool that tests whether a learner truly understands a systems concept — or just sounds like they do.

Built for the 100x Hackathon (Track A).

## How it works

1. **Sign up** → pick your domain (Developer, Marketing, Sales, etc.)
2. **Choose a concept** — Backend, Frontend, API, Interface, Database, or Authentication
3. **Generate a personalized opening question** — the LLM crafts a question framed in your domain
4. **Explain it from scratch** — write your understanding
5. **LLM finds the gap** — the Socratic evaluator pinpoints the exact sentence where your reasoning shifts from genuine derivation to memorized phrasing
6. **Answer the follow-up** — address the missing layer directly
7. **LLM advisory + human review** — the operator (not the model) makes the final call on whether the gap is closed

## Stack

| Layer | Tool |
|---|---|
| Frontend | Flask + Jinja2 |
| Backend | Flask (Python) |
| Auth | Manual (werkzeug security + Supabase DB) |
| Database | Supabase Postgres |
| LLM | Groq (llama-3.3-70b-versatile) |
| Deploy | Render |

## Project structure

```
concept-check/
  app.py                 # Flask application with all routes
  requirements.txt       # Python dependencies
  .gitignore
  static/style.css       # Styles
  templates/
    base.html            # Layout shell
    auth.html            # Landing page with login/signup modals
    onboarding.html      # Domain selection
    dashboard.html       # Concept picker + question generator
    followup.html        # Gap + follow-up + second attempt
    result.html          # Full session summary
    admin.html           # Operator review panel
  tests/
    test_app.py          # 20 pytest tests
```

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | Supabase service role key (from Project Settings → API) |
| `GROQ_API_KEY` | Yes | Groq API key |
| `FLASK_SECRET_KEY` | Yes | Any random string for session signing |
| `ADMIN_EMAIL` | Yes | Email address that can access `/admin/review/` |

## Deploy on Render

1. Push this repo to GitHub
2. Create a new **Web Service** on Render
3. Connect your repo
4. Set **Build command**: `pip install -r requirements.txt`
5. Set **Start command**: `gunicorn app:app`
6. Add all 5 environment variables in Render dashboard
7. Deploy

## Run locally

```bash
cd concept-check
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your keys
python app.py
```

Then open `http://127.0.0.1:5000`.

## Run tests

```bash
pip install pytest
python -m pytest tests/test_app.py -v
```

## Hypothesis

A learner who can explain a systems concept correctly in their own words may still fail to transfer, generalize, or operationally derive that concept under a targeted follow-up. Naming the exact gap — instead of reteaching the whole concept — is sufficient for most learners to improve on a second attempt.

See `HYPOTHESIS.md` for the full pre-commitment document.
