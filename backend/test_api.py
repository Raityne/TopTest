import os
import unittest
import io
import uuid
from datetime import date
from unittest.mock import patch
from PIL import Image
from fastapi.testclient import TestClient
from psycopg import sql
import main

USER = dict(
    username="student",
    firstName="Иван",
    lastName="Петров",
    phone="+79990000001",
    password="Test123!",
    birthDay="2000-01-01",
)
POST = dict(title="Карелия", description="Утро", content="Туман над озером")


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = "test_" + uuid.uuid4().hex
        with main.connect() as db:
            db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        cls.addClassCleanup(cls.drop_schema, schema)
        cls.enterClassContext(
            patch.dict(os.environ, PGOPTIONS="-c search_path=" + schema)
        )
        cls.client = cls.enterClassContext(TestClient(main.app))
        cls.headers = []
        for record in [USER, dict(USER, username="second", phone="+79990000002")]:
            r = cls.client.post("/api/registration", data=record)
            r.raise_for_status()
            r = cls.client.post(
                "/api/login", json={k: record[k] for k in ("username", "password")}
            )
            r.raise_for_status()
            cls.headers.append({"X-Auth-Token": r.json()["token"]})

    @staticmethod
    def drop_schema(schema):
        with main.connect() as db:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

    def test_duplicates(self):
        for key, record in [
            ("username", dict(USER, phone="+79990000003")),
            ("phone", dict(USER, username="third")),
        ]:
            r = self.client.post("/api/registration", data=record)
            self.assertEqual(r.status_code, 400)
            self.assertEqual(r.json()["message"][0]["path"], key)

    def test_validation(self):
        for field, value in [
            ("firstName", "а"),
            ("lastName", "x" * 21),
            ("phone", "123"),
            ("username", "a!a"),
            ("password", "aaaaAAAA1"),
            ("password", "abcdefg!"),
            ("birthDay", "bad"),
            ("birthDay", str(date.today())),
            ("birthDay", "1900-01-01"),
        ]:
            with self.subTest(field=field, value=value):
                r = self.client.post("/api/registration", data={**USER, field: value})
                self.assertEqual(r.status_code, 400)
                self.assertEqual(r.json()["message"][0]["path"], field)

    def test_access(self):
        self.assertEqual(self.client.post("/api/login", json={}).status_code, 400)
        self.assertEqual(
            self.client.post(
                "/api/login", json=dict(username="student", password="bad")
            ).status_code,
            401,
        )
        self.assertEqual(self.client.get("/api/posts").status_code, 403)
        self.assertEqual(
            self.client.get("/api/posts", headers={"X-Auth-Token": "bad"}).status_code,
            403,
        )

    def test_post_limits(self):
        for k, n in [("title", 40), ("description", 100), ("content", 1000)]:
            self.assertEqual(
                self.client.post(
                    "/api/createPost",
                    headers=self.headers[0],
                    data={**POST, k: "я" * (n + 1)},
                ).status_code,
                400,
            )
        for data in (b"bad", b"x" * (2097152 + 1)):
            self.assertEqual(
                self.client.post(
                    "/api/createPost",
                    headers=self.headers[0],
                    data=POST,
                    files={"image": ("test.jpg", data)},
                ).status_code,
                400,
            )

    def test_flow(self):
        owner, other = self.headers
        c = self.client
        first = c.post("/api/createPost", headers=owner, data=POST).json()["item"]
        self.assertIsNone(first["mainImage"])
        buf = io.BytesIO()
        Image.new("RGB", (16, 16)).save(buf, "PNG")
        second = c.post(
            "/api/createPost",
            headers=owner,
            data=POST,
            files={"image": ("test.png", buf.getvalue())},
        ).json()["item"]
        self.assertEqual(
            c.get(second["mainImage"]["cdnUrl"]).headers["content-type"], "image/jpeg"
        )
        self.assertEqual(c.get("/api/posts", headers=other).json()[:2], [second, first])
        url = "/api/posts/" + str(second["id"])
        self.assertEqual(c.get(url, headers=other).json(), second)
        self.assertEqual(c.put(url, headers=other, data=POST).status_code, 403)
        self.assertEqual(c.delete(url, headers=other).status_code, 403)
        self.assertEqual(
            c.put(url, headers=owner, data=dict(POST, title="Озеро")).json()["title"],
            "Озеро",
        )
        self.assertEqual(c.delete(url, headers=owner).status_code, 204)
        self.assertEqual(c.get(url, headers=owner).status_code, 404)

    def test_swagger(self):
        self.assertEqual(self.client.get("/docs").status_code, 200)
        doc = self.client.get("/openapi.json").json()
        actual = {
            (r.path, m.lower())
            for r in main.app.routes
            if r.path.startswith("/api/")
            for m in r.methods
        }
        self.assertEqual(
            actual,
            {(p, m) for p, d in doc["paths"].items() for m in d if m != "parameters"},
        )
