import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from src import app as application


class TeacherAdminTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password_hash = application.password_hash.hash("test-password")

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.credentials_file = Path(self.directory.name) / "teachers.json"
        self.credentials_file.write_text(
            json.dumps({"teacher": self.password_hash}), encoding="utf-8"
        )
        self.credentials_patch = patch.object(application, "CREDENTIALS_FILE", self.credentials_file)
        self.credentials_patch.start()
        self.original_activities = copy.deepcopy(application.activities)
        application.sessions.clear()
        self.client = TestClient(application.app)

    def tearDown(self):
        self.client.close()
        application.activities.clear()
        application.activities.update(self.original_activities)
        application.sessions.clear()
        self.credentials_patch.stop()
        self.directory.cleanup()

    def login(self):
        return self.client.post(
            "/auth/login", json={"username": "teacher", "password": "test-password"}
        )

    def test_public_can_view_but_cannot_change_registrations(self):
        self.assertEqual(self.client.get("/activities").status_code, 200)
        before = copy.deepcopy(application.activities["Chess Club"]["participants"])
        self.assertEqual(
            self.client.post("/activities/Chess Club/signup", params={"email": "new@example.com"}).status_code,
            401,
        )
        self.assertEqual(
            self.client.delete(
                "/activities/Chess Club/unregister", params={"email": before[0]}
            ).status_code,
            401,
        )
        self.assertEqual(application.activities["Chess Club"]["participants"], before)

    def test_login_allows_registration_and_logout_revokes_access(self):
        login = self.login()
        self.assertEqual(login.status_code, 200)
        headers = {"Authorization": f"Bearer {login.json()['token']}"}
        self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 200)
        self.assertEqual(
            self.client.post(
                "/activities/Chess Club/signup", params={"email": "new@example.com"}, headers=headers
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.delete(
                "/activities/Chess Club/unregister", params={"email": "new@example.com"}, headers=headers
            ).status_code,
            200,
        )
        self.assertEqual(self.client.post("/auth/logout", headers=headers).status_code, 200)
        self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 401)
        self.assertEqual(
            self.client.post(
                "/activities/Chess Club/signup", params={"email": "new@example.com"}, headers=headers
            ).status_code,
            401,
        )

    def test_bad_credentials_and_expired_tokens_are_rejected(self):
        for username, password in [("teacher", "wrong"), ("unknown", "test-password")]:
            response = self.client.post(
                "/auth/login", json={"username": username, "password": password}
            )
            self.assertEqual(response.status_code, 401)

        token = self.login().json()["token"]
        application.sessions[token] = datetime.now(timezone.utc) - timedelta(seconds=1)
        self.assertEqual(
            self.client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code,
            401,
        )

    def test_unavailable_or_invalid_credentials_are_reported(self):
        self.credentials_file.unlink()
        self.assertEqual(self.login().status_code, 503)
        self.credentials_file.write_text('{"teacher": "not-a-hash"}', encoding="utf-8")
        self.assertEqual(self.login().status_code, 503)
        self.credentials_file.write_text(
            '{"teacher": "$argon2id$v=19$m=65536,t=3,p=4$broken$broken"}',
            encoding="utf-8",
        )
        self.assertEqual(self.login().status_code, 503)

    def test_account_setup_writes_password_hashes(self):
        self.credentials_file.unlink()
        env = os.environ.copy()
        env["TEACHER_CREDENTIALS_FILE"] = str(self.credentials_file)
        result = subprocess.run(
            [sys.executable, "src/manage_teachers.py", "teacher"],
            input="new-test-password\nnew-test-password\n",
            text=True,
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        saved = json.loads(self.credentials_file.read_text(encoding="utf-8"))
        self.assertNotEqual(saved["teacher"], "new-test-password")
        self.assertTrue(application.password_hash.verify("new-test-password", saved["teacher"]))


if __name__ == "__main__":
    unittest.main()
