import asyncio
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import api
from db import create_session, initialize_database, save_message


class ASGITestClient:
    def __init__(self, application):
        self.application = application

    def request(self, method, path, body=None, headers=None):
        encoded_body = b"" if body is None else json.dumps(body).encode("utf-8")
        request_sent = False
        sent_messages = []
        raw_headers = [
            (b"host", b"testserver"),
            (b"content-type", b"application/json"),
        ]
        if headers:
            for name, value in headers.items():
                raw_headers.append(
                    (name.lower().encode("ascii"), value.encode("utf-8"))
                )

        async def receive():
            nonlocal request_sent
            if request_sent:
                return {"type": "http.disconnect"}
            request_sent = True
            return {
                "type": "http.request",
                "body": encoded_body,
                "more_body": False,
            }

        async def send(message):
            sent_messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "root_path": "",
            "headers": raw_headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
            "state": {},
        }
        asyncio.run(self.application(scope, receive, send))

        response_start = next(
            message
            for message in sent_messages
            if message["type"] == "http.response.start"
        )
        response_body = b"".join(
            message.get("body", b"")
            for message in sent_messages
            if message["type"] == "http.response.body"
        )
        return response_start["status"], json.loads(response_body)


class ApiTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.db_path = Path(temporary_directory.name) / "api.sqlite3"
        database_patch = patch("api.DATABASE_PATH", self.db_path)
        database_patch.start()
        self.addCleanup(database_patch.stop)
        initialize_database(self.db_path)
        self.client = ASGITestClient(api.app)
        self.user_id, self.auth_headers, self.user_email = self._register_user(
            "api_tester", "api_tester@example.com", "StrongPass!123"
        )

    def _register_user(self, username, email, password):
        reg_status, reg_body = self.client.request(
            "POST",
            "/api/auth/register",
            {"username": username, "email": email, "password": password},
        )
        self.assertEqual(reg_status, 200)
        headers = {"Authorization": f"Bearer {reg_body['access_token']}"}
        return reg_body["user_id"], headers, reg_body["email"]

    def test_chat_and_history_require_bearer_token(self):
        chat_status, _ = self.client.request(
            "POST",
            "/api/chat",
            {"question": "Where did Apollo 11 land?", "period": "Apollo 11"},
        )
        history_status, _ = self.client.request(
            "GET",
            "/api/sessions/any-session/messages",
        )
        self.assertEqual(chat_status, 401)
        self.assertEqual(history_status, 401)

    def test_auth_login_with_username_or_email_and_logout_flow(self):
        wrong_status, _ = self.client.request(
            "POST",
            "/api/auth/login",
            {"username_or_email": "api_tester", "password": "WrongPassword!"},
        )
        self.assertEqual(wrong_status, 401)

        username_status, username_body = self.client.request(
            "POST",
            "/api/auth/login",
            {"username_or_email": "api_tester", "password": "StrongPass!123"},
        )
        self.assertEqual(username_status, 200)
        self.assertEqual(username_body["username"], "api_tester")
        self.assertEqual(username_body["email"], "api_tester@example.com")

        email_status, email_body = self.client.request(
            "POST",
            "/api/auth/login",
            {"username_or_email": "API_TESTER@EXAMPLE.COM", "password": "StrongPass!123"},
        )
        self.assertEqual(email_status, 200)
        self.assertEqual(email_body["user_id"], username_body["user_id"])
        token_headers = {"Authorization": f"Bearer {email_body['access_token']}"}

        logout_status, _ = self.client.request(
            "POST", "/api/auth/logout", headers=token_headers
        )
        self.assertEqual(logout_status, 200)

        after_status, _ = self.client.request(
            "GET", "/api/sessions/missing/messages", headers=token_headers
        )
        self.assertEqual(after_status, 401)

    def test_other_user_cannot_access_session_history(self):
        other_user_id, other_headers, _ = self._register_user(
            "other_user", "other_user@example.com", "AnotherPass!123"
        )
        del other_user_id
        session_id = create_session("Apollo 11", self.db_path, user_id=self.user_id)

        status, _ = self.client.request(
            "GET",
            f"/api/sessions/{session_id}/messages",
            headers=other_headers,
        )
        self.assertEqual(status, 403)

    def test_post_chat_validates_and_reuses_backend(self):
        expected = {
            "session_id": "session-1",
            "user_message_id": 1,
            "assistant_message_id": 2,
            "status": "answered",
            "documented_answer": "A sourced answer.",
            "fictional_dialogue": None,
            "fictional_notice": None,
            "timeline": [],
            "sources": [],
            "refusal_reason": None,
        }
        with patch("api.answer_question", return_value=expected) as chat_backend:
            status, response = self.client.request(
                "POST",
                "/api/chat",
                {
                    "question": "  Where did Apollo 11 land?  ",
                    "period": " Apollo 11 ",
                    "session_id": None,
                },
                headers=self.auth_headers,
            )

        self.assertEqual(status, 200)
        self.assertEqual(response, expected)
        chat_backend.assert_called_once_with(
            "Where did Apollo 11 land?",
            "Apollo 11",
            api.SUPPORTED_PERIODS,
            session_id=None,
            db_path=self.db_path,
            user_id=self.user_id,
        )

    def test_get_history_returns_messages_and_sources(self):
        session_id = create_session("Apollo 11", self.db_path, user_id=self.user_id)
        source = {
            "id": "nasa-apollo-11-overview",
            "title": "Apollo 11 Mission Overview",
            "citation": "NASA, Apollo 11 Mission Overview.",
        }
        save_message(
            session_id,
            "user",
            "Where did Apollo 11 land?",
            db_path=self.db_path,
        )
        save_message(
            session_id,
            "assistant",
            "A sourced answer.",
            response_type="documented_fact",
            sources_json=json.dumps([source]),
            db_path=self.db_path,
        )

        status, response = self.client.request(
            "GET",
            f"/api/sessions/{session_id}/messages",
            headers=self.auth_headers,
        )

        self.assertEqual(status, 200)
        self.assertEqual(response["session_id"], session_id)
        self.assertEqual(response["period"], "Apollo 11")
        self.assertEqual(len(response["messages"]), 2)
        self.assertEqual(response["messages"][0]["role"], "user")
        self.assertEqual(response["messages"][1]["sources"], [source])

    def test_unknown_period_and_session_return_404(self):
        with patch("api.answer_question") as chat_backend:
            period_status, _ = self.client.request(
                "POST",
                "/api/chat",
                {"question": "A valid question", "period": "Unknown period"},
                headers=self.auth_headers,
            )
            session_status, _ = self.client.request(
                "POST",
                "/api/chat",
                {
                    "question": "A valid question",
                    "period": "Apollo 11",
                    "session_id": "missing-session",
                },
                headers=self.auth_headers,
            )

        history_status, _ = self.client.request(
            "GET",
            "/api/sessions/missing-session/messages",
            headers=self.auth_headers,
        )
        self.assertEqual(period_status, 404)
        self.assertEqual(session_status, 404)
        self.assertEqual(history_status, 404)
        chat_backend.assert_not_called()

    def test_invalid_chat_fields_return_safe_422(self):
        status, response = self.client.request(
            "POST",
            "/api/chat",
            {"question": "   ", "period": "Apollo 11"},
            headers=self.auth_headers,
        )

        self.assertEqual(status, 422)
        self.assertIn("detail", response)
        self.assertNotIn("input", response["detail"][0])

    def test_provider_and_database_errors_are_safe(self):
        with patch(
            "api.answer_question",
            side_effect=RuntimeError("A private provider error"),
        ):
            provider_status, provider_response = self.client.request(
                "POST",
                "/api/chat",
                {"question": "Where did Apollo 11 land?", "period": "Apollo 11"},
                headers=self.auth_headers,
            )

        session_id = create_session("Apollo 11", self.db_path, user_id=self.user_id)
        with patch("api.get_messages", side_effect=sqlite3.OperationalError("private")):
            database_status, database_response = self.client.request(
                "GET",
                f"/api/sessions/{session_id}/messages",
                headers=self.auth_headers,
            )

        self.assertEqual(provider_status, 503)
        self.assertNotIn("private", provider_response["detail"])
        self.assertEqual(database_status, 500)
        self.assertNotIn("private", database_response["detail"])

    def test_chat_database_error_returns_safe_500(self):
        with patch(
            "api.answer_question",
            side_effect=sqlite3.OperationalError("private database path"),
        ):
            status, response = self.client.request(
                "POST",
                "/api/chat",
                {"question": "Where did Apollo 11 land?", "period": "Apollo 11"},
                headers=self.auth_headers,
            )

        self.assertEqual(status, 500)
        self.assertEqual(response["detail"], "Database operation failed.")

    def test_history_rejects_malformed_source_references(self):
        session_id = create_session("Apollo 11", self.db_path, user_id=self.user_id)
        save_message(
            session_id,
            "assistant",
            "A stored response.",
            response_type="documented_fact",
            sources_json=json.dumps(
                [{"id": "", "title": "Missing source ID", "citation": "Citation"}]
            ),
            db_path=self.db_path,
        )

        status, response = self.client.request(
            "GET",
            f"/api/sessions/{session_id}/messages",
            headers=self.auth_headers,
        )

        self.assertEqual(status, 500)
        self.assertEqual(response["detail"], "Stored message history is invalid.")

    def test_post_chat_accepts_all_added_periods(self):
        periods = (
            "Future Period",
            "Modern Historical Period",
            "Industrial Period",
            "Ancient Period",
            "India 2050",
            "India 2100",
            "India 2200",
            "Tirumala Venkateswara Temple",
            "Ayodhya Kingdom",
            "Mithila Kingdom",
            "Chitrakoot Forest",
            "Panchavati",
            "Kishkindha Kingdom",
            "Rameswaram and Ram Setu",
            "Lanka Kingdom",
            "Rama Pattabhishekam",
            "Indian Freedom Struggle",
            "Independence in 1947",
        )
        for period in periods:
            expected = {
                "session_id": f"session-{period}",
                "user_message_id": 1,
                "assistant_message_id": 2,
                "status": "answered",
                "documented_answer": f"Overview for {period}.",
                "fictional_dialogue": None,
                "fictional_notice": None,
                "timeline": [],
                "sources": [],
                "refusal_reason": None,
            }
            with patch("api.answer_question", return_value=expected) as chat_backend:
                status, response = self.client.request(
                    "POST",
                    "/api/chat",
                    {
                        "question": f"Tell me about {period}",
                        "period": period,
                        "session_id": None,
                    },
                    headers=self.auth_headers,
                )
            self.assertEqual(status, 200)
            self.assertEqual(response, expected)
            chat_backend.assert_called_once_with(
                f"Tell me about {period}",
                period,
                api.SUPPORTED_PERIODS,
                session_id=None,
                db_path=self.db_path,
                user_id=self.user_id,
            )


if __name__ == "__main__":
    unittest.main()
