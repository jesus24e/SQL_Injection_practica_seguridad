import os
import sys
import unittest
from unittest.mock import patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP_DIR = os.path.join(ROOT, "app")
sys.path.insert(0, APP_DIR)

os.environ["FLASK_SECRET_KEY"] = "test-only-secret-key-0123456789abcdef0123456789"
os.environ["DB_HOST"] = "localhost"
os.environ["DB_USER"] = "test_user"
os.environ["DB_PASS"] = "test_password"
os.environ["DB_NAME"] = "registros"
os.environ["SESSION_COOKIE_SECURE"] = "false"

from app import app, parse_id, validar_registro  # noqa: E402
from security import hash_password, verify_password  # noqa: E402


class SecurityHelperTests(unittest.TestCase):
    def test_password_hash_is_not_plaintext_and_verifies(self):
        hashed = hash_password("Example-Password-2026")
        self.assertNotEqual(hashed, "Example-Password-2026")
        self.assertTrue(verify_password("Example-Password-2026", hashed))
        self.assertFalse(verify_password("wrong-password", hashed))

    def test_id_validation_rejects_sql_payload(self):
        with self.assertRaises(ValueError):
            parse_id("1 OR 1=1")
        with self.assertRaises(ValueError):
            parse_id("0")
        self.assertEqual(parse_id("12"), 12)

    def test_record_validation_keeps_quotes_as_data(self):
        values, error = validar_registro({
            "nombre": "O'Connor",
            "email": "oconnor@example.com",
            "telefono": "5555",
            "notas": "Nota de prueba",
        })
        self.assertIsNone(error)
        self.assertEqual(values["nombre"], "O'Connor")

    def test_record_validation_rejects_invalid_email(self):
        values, error = validar_registro({"nombre": "Ana", "email": "no-es-correo"})
        self.assertIsNone(values)
        self.assertIn("correo", error)


class ApplicationRouteTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.client = app.test_client()

    def csrf(self):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as sess:
            return sess["_csrf_token"]

    def login_session(self, role="admin"):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["user"] = "admin"
            sess["role"] = role
            sess["_csrf_token"] = "test-csrf-token"

    @patch("app.run_query", return_value=[])
    def test_login_payload_is_bound_as_parameter(self, mocked_query):
        token = self.csrf()
        payload = "' OR '1'='1' -- "
        response = self.client.post("/login", data={
            "csrf_token": token,
            "username": payload,
            "password": "anything",
        })
        self.assertEqual(response.status_code, 200)
        sql, params = mocked_query.call_args.args
        self.assertNotIn(payload, sql)
        self.assertEqual(params, (payload,))

    @patch("app.run_query")
    def test_search_payload_is_bound_as_parameter(self, mocked_query):
        self.login_session()
        payload = "%' OR 1=1 --"
        mocked_query.return_value = []
        response = self.client.get("/registros", query_string={"q": payload})
        self.assertEqual(response.status_code, 200)
        sql, params = mocked_query.call_args.args
        self.assertNotIn(payload, sql)
        self.assertEqual(params, (f"%{payload}%", f"%{payload}%"))

    @patch("app.run_query")
    def test_numeric_endpoint_rejects_sql_payload_before_database(self, mocked_query):
        self.login_session()
        response = self.client.get("/registro?id=1%20UNION%20SELECT%201")
        self.assertEqual(response.status_code, 400)
        mocked_query.assert_not_called()

    @patch("app.run_query", return_value=1)
    def test_new_record_uses_parameters_and_csrf(self, mocked_query):
        self.login_session()
        payload = "x' OR '1'='1"
        response = self.client.post("/registros/nuevo", data={
            "csrf_token": "test-csrf-token",
            "nombre": payload,
            "email": "test@example.com",
            "telefono": "5555",
            "notas": "prueba",
        })
        self.assertEqual(response.status_code, 302)
        sql, params = mocked_query.call_args.args[:2]
        self.assertNotIn(payload, sql)
        self.assertEqual(params[0], payload)

    @patch("app.run_query")
    def test_post_without_csrf_is_rejected(self, mocked_query):
        self.login_session()
        response = self.client.post("/registros/eliminar", data={"id": "1"})
        self.assertEqual(response.status_code, 400)
        mocked_query.assert_not_called()

    def test_reset_is_admin_only(self):
        self.login_session(role="user")
        response = self.client.post("/reset", data={"csrf_token": "test-csrf-token"})
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main(verbosity=2)
