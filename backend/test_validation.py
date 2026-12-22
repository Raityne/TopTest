"""Проверки правил регистрации без соединения с БД."""
import unittest
from unittest.mock import patch
from datetime import date
from fastapi import HTTPException
from main import validate

VALID = dict(firstName="Аня", lastName="Орлова", username="user1",
             phone="+79990000001", birthDay="2000-01-10", password="Test123!")


class RegistrationTests(unittest.TestCase):
    def rejected(self, field, values):
        for value in values:
            with self.subTest(field=field, value=value):
                with self.assertRaises(HTTPException) as ctx:
                    validate({**VALID, field: value}, "Registration")
                self.assertEqual(ctx.exception.status_code, 400)
                self.assertEqual(ctx.exception.detail["message"][0]["path"], field)

    def test_names(self):
        for field in ("firstName", "lastName", "username"):
            self.rejected(field, ["aa", "a" * 21, "   "])
            for n in (3, 20):
                validate({**VALID, field: "a" * n}, "Registration")
        self.rejected("username", ["Логин", "user_1"])

    def test_phone(self):
        self.rejected("phone", ["79990000001", "+7999000000", "+7999000000a", "+799900000012"])

    def test_password(self):
        self.rejected("password", ["Test12!", "Test12345678!", "test123!", "TEST123!", "Testtest!", "Test1234"])
        for value in ("Test123!", "Test1234567!"):
            validate(dict(VALID, password=value), "Registration")

    def test_birthday(self):
        class Clock(date):
            @classmethod
            def today(cls):
                return cls(2026, 12, 22)
        with patch("main.date", Clock):
            for value in ("2008-12-22", "1925-12-23"):
                validate(dict(VALID, birthDay=value), "Registration")
            self.rejected("birthDay", ["2008-12-23", "1925-12-22", "2005-02-29"])
