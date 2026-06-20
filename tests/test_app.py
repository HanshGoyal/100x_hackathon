import pytest
from app import app
from unittest.mock import patch, MagicMock


def mock_table(data=None):
    m = MagicMock()
    m.execute.return_value = MagicMock(data=data or [])
    m.select.return_value = m
    m.eq.return_value = m
    m.insert.return_value = m
    m.update.return_value = m
    m.order.return_value = m
    return m


def mock_groq_response(text):
    m = MagicMock()
    m.choices = [MagicMock(message=MagicMock(content=text))]
    return m


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


class TestLandingAndAuth:
    def test_index_redirects_to_auth_when_logged_out(self, client):
        resp = client.get("/", follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth" in resp.location

    def test_index_redirects_to_dashboard_when_logged_in(self, client):
        with client.session_transaction() as sess:
            sess["user_id"] = "user-1"
        resp = client.get("/", follow_redirects=False)
        assert resp.status_code == 302
        assert "/dashboard" in resp.location

    def test_auth_page_renders(self, client):
        resp = client.get("/auth")
        assert resp.status_code == 200
        assert b"Concept Check" in resp.data

    @patch("app.supabase")
    def test_signup_creates_user_and_redirects(self, mock_supabase, client):
        table_mock = MagicMock()
        select_chain = MagicMock()
        select_chain.eq.return_value.execute.return_value = MagicMock(data=[])
        table_mock.select.return_value = select_chain
        insert_exec = MagicMock()
        insert_exec.execute.return_value = MagicMock(data=[{"id": "uid", "email": "a@b.com", "name": "Alice", "domain": ""}])
        table_mock.insert.return_value = insert_exec
        mock_supabase.table.return_value = table_mock

        resp = client.post("/signup", data={"email": "a@b.com", "password": "secret", "name": "Alice"})
        assert resp.status_code == 302
        assert "/onboarding" in resp.location
        with client.session_transaction() as sess:
            assert sess["name"] == "Alice"

    @patch("app.supabase")
    def test_signup_rejects_duplicate(self, mock_supabase, client):
        mock_supabase.table.return_value = mock_table([{"id": "1", "email": "a@b.com"}])
        resp = client.post("/signup", data={"email": "a@b.com", "password": "secret", "name": "A"})
        assert resp.status_code == 200
        assert b"Email already registered" in resp.data

    @patch("app.supabase")
    def test_login_success(self, mock_supabase, client):
        from werkzeug.security import generate_password_hash
        pw_hash = generate_password_hash("secret", method="pbkdf2:sha256")
        mock_supabase.table.return_value = mock_table([
            {"id": "uid", "email": "a@b.com", "password_hash": pw_hash, "name": "Alice", "domain": "Dev"}
        ])
        resp = client.post("/login", data={"email": "a@b.com", "password": "secret"})
        assert resp.status_code == 302
        assert "/dashboard" in resp.location

    @patch("app.supabase")
    def test_login_failure(self, mock_supabase, client):
        mock_supabase.table.return_value = mock_table([])
        resp = client.post("/login", data={"email": "a@b.com", "password": "wrong"})
        assert resp.status_code == 200
        assert b"Invalid email or password" in resp.data

    def test_logout_clears_session(self, client):
        with client.session_transaction() as sess:
            sess["user_id"] = "uid"
        resp = client.get("/logout", follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth" in resp.location


class TestOnboarding:
    def test_get_requires_auth(self, client):
        resp = client.get("/onboarding", follow_redirects=False)
        assert resp.status_code == 302

    def test_get_renders_when_logged_in(self, client):
        with client.session_transaction() as sess:
            sess["user_id"] = "uid"
        resp = client.get("/onboarding")
        assert resp.status_code == 200
        assert b"domain" in resp.data.lower()

    @patch("app.supabase")
    def test_post_saves_domain(self, mock_supabase, client):
        table_mock = MagicMock()
        update_chain = MagicMock()
        update_chain.eq.return_value.execute.return_value = MagicMock(data=[])
        table_mock.update.return_value = update_chain
        mock_supabase.table.return_value = table_mock

        with client.session_transaction() as sess:
            sess["user_id"] = "uid"

        resp = client.post("/onboarding", data={"domain": "Marketing"})
        assert resp.status_code == 302
        assert "/dashboard" in resp.location

        with client.session_transaction() as sess:
            assert sess["domain"] == "Marketing"


class TestDashboard:
    def test_requires_auth(self, client):
        resp = client.get("/dashboard", follow_redirects=False)
        assert resp.status_code == 302

    @patch("app.supabase")
    def test_renders_with_concepts(self, mock_supabase, client):
        concepts_mock = MagicMock()
        concepts_mock.select.return_value.execute.return_value = MagicMock(data=[
            {"id": "c1", "label": "API"}
        ])
        sessions_mock = MagicMock()
        sessions_mock.select.return_value.eq.return_value.order.return_value.execute.return_value = MagicMock(data=[])

        def side_effect(name):
            return sessions_mock if name == "sessions" else concepts_mock
        mock_supabase.table.side_effect = side_effect

        with client.session_transaction() as sess:
            sess["user_id"] = "uid"
            sess["name"] = "Alice"
        resp = client.get("/dashboard")
        assert resp.status_code == 200
        assert b"Alice" in resp.data
        assert b"API" in resp.data


class TestSubmitFirst:
    @patch("app.groq_client")
    @patch("app.supabase")
    def test_submit_first_creates_session(self, mock_supabase, mock_groq, client):
        table_mock = MagicMock()
        table_mock.select.return_value.eq.return_value.execute.return_value = MagicMock(data=[{"id": "c1", "label": "API"}])
        insert_mock = MagicMock()
        insert_mock.execute.return_value = MagicMock(data=[{"id": "s1"}])
        table_mock.insert.return_value = insert_mock
        mock_supabase.table.return_value = table_mock

        mock_groq.chat.completions.create.return_value = mock_groq_response(
            "GAP SENTENCE: test\nMISSING LAYER: test\nFOLLOW UP QUESTION: test?\nVERDICT: test"
        )

        with client.session_transaction() as sess:
            sess["user_id"] = "uid"
            sess["domain"] = "Dev"

        resp = client.post("/submit-first", data={
            "concept_id": "c1",
            "generated_opening_question": "Q?",
            "first_explanation": "This is a sufficiently long explanation to pass the thirty character minimum validation check."
        })
        assert resp.status_code == 302
        assert "/followup/s1" in resp.location


class TestOwnership:
    @patch("app.supabase")
    def test_followup_blocks_other_user(self, mock_supabase, client):
        mock_supabase.table.return_value = mock_table([])
        with client.session_transaction() as sess:
            sess["user_id"] = "uid"
        resp = client.get("/followup/some-id")
        assert resp.status_code == 403

    @patch("app.supabase")
    def test_result_blocks_other_user(self, mock_supabase, client):
        mock_supabase.table.return_value = mock_table([])
        with client.session_transaction() as sess:
            sess["user_id"] = "uid"
        resp = client.get("/result/some-id")
        assert resp.status_code == 403

    @patch("app.supabase")
    def test_submit_second_blocks_other_user(self, mock_supabase, client):
        mock_supabase.table.return_value = mock_table([])
        with client.session_transaction() as sess:
            sess["user_id"] = "uid"
        resp = client.post("/submit-second/some-id", data={"second_attempt": "test"})
        assert resp.status_code == 403


class TestAdminReview:
    @patch("app.supabase")
    def test_admin_review_get(self, mock_supabase, client):
        sessions_mock = MagicMock()
        sessions_mock.select.return_value.eq.return_value.execute.return_value = MagicMock(data=[{
            "id": "s1", "concept_id": "c1",
            "generated_opening_question": "Q", "first_explanation": "A",
            "gap_sentence": "G", "missing_layer": "M", "follow_up_question": "F",
            "second_attempt": "B", "llm_second_assessment": "L", "gap_closed": None
        }])
        concepts_mock = MagicMock()
        concepts_mock.select.return_value.eq.return_value.execute.return_value = MagicMock(data=[
            {"id": "c1", "label": "API"}
        ])

        def side_effect(name):
            return concepts_mock if name == "concepts" else sessions_mock
        mock_supabase.table.side_effect = side_effect

        with client.session_transaction() as sess:
            sess["email"] = "your_email@example.com"

        resp = client.get("/admin/review/s1")
        assert resp.status_code == 200

    @patch("app.supabase")
    def test_admin_review_post(self, mock_supabase, client):
        mock_supabase.table.return_value = mock_table()
        with client.session_transaction() as sess:
            sess["email"] = "your_email@example.com"
        resp = client.post("/admin/review/s1", data={"gap_closed": "true"})
        assert resp.status_code == 302


def test_protected_routes_redirect_when_logged_out(client):
    routes = [
        ("/dashboard", "GET", 302),
        ("/onboarding", "GET", 302),
        ("/onboarding", "POST", 302),
        ("/generate-question", "POST", 401),
        ("/submit-first", "POST", 302),
        ("/followup/s1", "GET", 302),
        ("/submit-second/s1", "POST", 302),
        ("/result/s1", "GET", 302),
    ]
    for path, method, expected in routes:
        if method == "GET":
            resp = client.get(path, follow_redirects=False)
        else:
            resp = client.post(path, follow_redirects=False)
        assert resp.status_code == expected, f"{method} {path} expected {expected} got {resp.status_code}"
