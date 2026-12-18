import ast
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import auth
import backend
from db import create_session, initialize_database, save_message


class AuthAndImageTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.db_path = Path(temporary_directory.name) / "auth.sqlite3"
        initialize_database(self.db_path)

    def test_register_and_authenticate_by_username_or_email(self):
        reg = auth.register_user(
            "student_01",
            "Student_01@Example.com",
            "StrongPass!1",
            db_path=self.db_path,
        )
        self.assertEqual(reg["username"], "student_01")
        self.assertEqual(reg["email"], "student_01@example.com")

        by_username = auth.authenticate_user(
            "student_01",
            "StrongPass!1",
            db_path=self.db_path,
        )
        self.assertEqual(by_username["user_id"], reg["user_id"])
        self.assertEqual(by_username["email"], "student_01@example.com")

        by_email = auth.authenticate_user(
            "STUDENT_01@example.com",
            "StrongPass!1",
            db_path=self.db_path,
        )
        self.assertEqual(by_email["user_id"], reg["user_id"])
        self.assertEqual(by_email["username"], "student_01")

    def test_register_validation_and_duplicate_checks(self):
        auth.register_user(
            "student_01",
            "student01@example.com",
            "StrongPass!1",
            db_path=self.db_path,
        )
        with self.assertRaises(ValueError):
            auth.register_user(
                "student_01",
                "different@example.com",
                "StrongPass!1",
                db_path=self.db_path,
            )
        with self.assertRaises(ValueError):
            auth.register_user(
                "student_02",
                "Student01@Example.com",
                "StrongPass!1",
                db_path=self.db_path,
            )
        with self.assertRaises(ValueError):
            auth.register_user(
                "student_03",
                "not-an-email",
                "StrongPass!1",
                db_path=self.db_path,
            )
        with self.assertRaises(ValueError):
            auth.register_user(
                "student_04",
                "student04@example.com",
                "short",
                db_path=self.db_path,
            )
        with self.assertRaises((ValueError, PermissionError)):
            auth.authenticate_user(
                "student_01",
                "WrongPass!1",
                db_path=self.db_path,
            )

    def test_streamlit_login_and_register_pages_gate_chat(self):
        app_path = str(Path(__file__).resolve().parent.parent / "app.py")
        with (
            patch("db.DEFAULT_DB_PATH", self.db_path),
            patch("backend.load_corpus", return_value={"documents": 20, "chunks": 21}),
        ):
            at = AppTest.from_file(app_path, default_timeout=10).run()
            self.assertFalse(at.exception)
            self.assertEqual(len(at.selectbox), 0)
            self.assertEqual(at.session_state["auth_page"], "Login")

            # Switch to the Register page and test password mismatch check.
            at.segmented_control(key="auth_page_nav").set_value("Register").run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["auth_page"], "Register")

            at.text_input(key="register_username").set_value("demo_student")
            at.text_input(key="register_email").set_value("demo_student@example.com")
            at.text_input(key="register_password").set_value("SecurePass!2026")
            at.text_input(key="register_confirm_password").set_value("MismatchPass!2026")
            at.button(key="register_submit_button").click().run()
            self.assertFalse(at.exception)
            self.assertIsNone(at.session_state["auth_user_id"])
            self.assertTrue(at.error)

            # Register cleanly with matching passwords.
            at.text_input(key="register_confirm_password").set_value("SecurePass!2026")
            at.button(key="register_submit_button").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["auth_username"], "demo_student")
            self.assertEqual(at.session_state["auth_email"], "demo_student@example.com")
            self.assertEqual(len(at.selectbox), 1)

            # Log out and verify Login page works with email.
            at.button(key="logout_button").click().run()
            self.assertFalse(at.exception)
            self.assertIsNone(at.session_state["auth_user_id"])
            self.assertEqual(len(at.selectbox), 0)

            at.text_input(key="login_identifier").set_value("demo_student@example.com")
            at.text_input(key="login_password").set_value("SecurePass!2026")
            at.button(key="login_submit_button").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["auth_username"], "demo_student")
            self.assertEqual(len(at.selectbox), 1)

    def test_all_source_ids_have_accessible_images_and_render_on_answer(self):
        root = Path(__file__).resolve().parent.parent
        app_path = root / "app.py"
        tree = ast.parse(app_path.read_text(encoding="utf-8"))
        source_images = None
        source_gallery_extras = None
        for node in tree.body:
            if isinstance(node, ast.AnnAssign):
                target_name = getattr(node.target, "id", None)
                if target_name == "SOURCE_IMAGES":
                    source_images = ast.literal_eval(node.value)
                elif target_name == "SOURCE_GALLERY_EXTRAS":
                    source_gallery_extras = ast.literal_eval(node.value)
        self.assertIsInstance(source_images, dict)
        self.assertIsInstance(source_gallery_extras, dict)

        for doc_path in sorted((root / "data").glob("*.txt")):
            metadata, _ = backend._read_source_file(doc_path)
            source_id = metadata["id"]
            self.assertIn(source_id, source_images)
            self.assertIn(source_id, source_gallery_extras)
            entries = (source_images[source_id],) + source_gallery_extras[source_id]
            self.assertGreaterEqual(len(entries), 3)
            for filename, caption, alt_text in entries:
                self.assertTrue((root / "assets" / "images" / filename).is_file())
                self.assertTrue(alt_text.strip())
                self.assertNotEqual(caption.strip(), alt_text.strip())
                self.assertFalse(alt_text.lower().startswith("image of"))

        reg = auth.register_user(
            "img_student",
            "img_student@example.com",
            "SecurePass!2026",
            db_path=self.db_path,
        )
        session_id = create_session("Apollo 11", self.db_path, user_id=str(reg["user_id"]))
        save_message(session_id, "user", "Where did Apollo 11 land?", db_path=self.db_path)
        assistant_msg_id = save_message(
            session_id,
            "assistant",
            "Apollo 11 landed in the Sea of Tranquility.",
            response_type="documented_fact",
            sources_json='[{"id":"nasa-apollo-11-overview","title":"Apollo 11 Mission Overview","citation":"NASA."}]',
            db_path=self.db_path,
        )

        with (
            patch("db.DEFAULT_DB_PATH", self.db_path),
            patch("backend.load_corpus", return_value={"documents": 20, "chunks": 21}),
        ):
            at = AppTest.from_file(str(app_path), default_timeout=10)
            at.session_state["auth_user_id"] = str(reg["user_id"])
            at.session_state["auth_username"] = "img_student"
            at.session_state["auth_email"] = "img_student@example.com"
            at.session_state["current_session_id"] = session_id
            at.session_state["last_assistant_message_id"] = assistant_msg_id
            at.session_state["last_response"] = {
                "status": "answered",
                "documented_answer": "Eagle landed in the Sea of Tranquility [nasa-apollo-11-overview].",
                "fictional_dialogue": None,
                "fictional_notice": None,
                "timeline": [],
                "sources": [
                    {
                        "id": "nasa-apollo-11-overview",
                        "title": "Apollo 11 Mission Overview",
                        "citation": "NASA.",
                    }
                ],
                "refusal_reason": None,
            }
            at.run()
            self.assertFalse(at.exception)
            self.assertEqual(len(at.get("image")), 3)

            at.session_state["last_response"] = {
                "status": "refused",
                "documented_answer": None,
                "fictional_dialogue": None,
                "fictional_notice": None,
                "timeline": [],
                "sources": [],
                "refusal_reason": "Unsupported question.",
            }
            at.run()
            self.assertFalse(at.exception)
            self.assertEqual(len(at.get("image")), 0)

    def test_voice_assistant_renders_controls_and_auto_read_toggle(self):
        root = Path(__file__).resolve().parent.parent
        app_path = root / "app.py"
        reg = auth.register_user(
            "voice_student",
            "voice_student@example.com",
            "SecurePass!2026",
            db_path=self.db_path,
        )
        session_id = create_session("Apollo 11", self.db_path, user_id=str(reg["user_id"]))
        save_message(session_id, "user", "Where did Apollo 11 land?", db_path=self.db_path)
        assistant_msg_id = save_message(
            session_id,
            "assistant",
            "Eagle landed at Tranquility Base [nasa-apollo-11-overview].",
            response_type="documented_fact",
            sources_json='[{"id":"nasa-apollo-11-overview","title":"Apollo 11 Mission Overview","citation":"NASA."}]',
            db_path=self.db_path,
        )

        with (
            patch("db.DEFAULT_DB_PATH", self.db_path),
            patch("backend.load_corpus", return_value={"documents": 20, "chunks": 21}),
        ):
            at = AppTest.from_file(str(app_path), default_timeout=10)
            at.session_state["auth_user_id"] = str(reg["user_id"])
            at.session_state["auth_username"] = "voice_student"
            at.session_state["auth_email"] = "voice_student@example.com"
            at.session_state["current_session_id"] = session_id
            at.session_state["last_assistant_message_id"] = assistant_msg_id
            at.session_state["last_response"] = {
                "status": "answered",
                "documented_answer": "**Eagle** landed at Tranquility Base [nasa-apollo-11-overview].",
                "fictional_dialogue": "Astronaut: Look at the Moon's horizon.",
                "fictional_notice": "Fictional dialogue",
                "timeline": [{"date": "1969", "event": "Apollo 11 lunar landing."}],
                "sources": [
                    {
                        "id": "nasa-apollo-11-overview",
                        "title": "Apollo 11 Mission Overview",
                        "citation": "NASA.",
                    }
                ],
                "refusal_reason": None,
            }
            at.run()
            self.assertFalse(at.exception)
            iframes = at.get("iframe")
            self.assertEqual(len(iframes), 1)
            iframe_html = str(getattr(iframes[0], "src", "") or iframes[0].proto.srcdoc)
            self.assertIn("Eagle landed at Tranquility Base.", iframe_html)
            self.assertIn("Timeline. 1969: Apollo 11 lunar landing.", iframe_html)
            self.assertIn("Fictional dialogue, not a historical quotation.", iframe_html)
            self.assertNotIn("[nasa-apollo-11-overview]", iframe_html)
            self.assertNotIn("**Eagle**", iframe_html)

            at.toggle(key="auto_read_answers").set_value(True).run()
            self.assertFalse(at.exception)
            self.assertTrue(at.session_state["auto_read_answers"])
            self.assertEqual(
                at.session_state["last_spoken_message_id"], str(assistant_msg_id)
            )
            updated_html = str(getattr(at.get("iframe")[0], "src", "") or at.get("iframe")[0].proto.srcdoc)
            self.assertIn('"autoPlay": true', updated_html)


if __name__ == "__main__":
    unittest.main()
