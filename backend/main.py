"""TopTest. REST API для учебного блога."""

import hashlib
import io
import os
import re
import secrets
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

import psycopg
import yaml
from fastapi import FastAPI, Depends, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from PIL import Image
from psycopg.rows import dict_row
from starlette.datastructures import UploadFile

ROOT = Path(__file__).parent
SPEC = yaml.safe_load((ROOT.parent / "docs" / "openapi.yaml").read_text(encoding="utf8"))
SPEC["servers"] = [{"url": "/"}]


def connect():
    return psycopg.connect(os.getenv("DATABASE_URL", ""), row_factory=dict_row)


@asynccontextmanager
async def startup(app):
    with connect() as db:
        db.execute((ROOT / "schema.sql").read_text(encoding="utf8"))
    yield


app = FastAPI(lifespan=startup)
app.openapi = lambda: SPEC


def fail(status, message, error="critical"):
    raise HTTPException(status, dict(error=error, code=status, message=message))


@app.exception_handler(HTTPException)
async def error_response(request, exc):
    if isinstance(exc.detail, dict):
        return JSONResponse(exc.detail, status_code=exc.status_code)
    return JSONResponse(
        dict(code=exc.status_code, error="critical", message=str(exc.detail)),
        status_code=exc.status_code,
    )


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse(
        dict(code=400, error="critical", message="Проверьте параметры запроса"),
        status_code=400,
    )


def invalid(field, text, code="1"):
    fail(400, [dict(message=text, path=field, code=code)], "validation unsuccessful")


def validate(data, model):
    """Берём ограничения из того же файла, который открывает Swagger."""
    schema = SPEC["components"]["schemas"][model]
    for key in schema["required"]:
        rules = schema["properties"][key]
        value = data.get(key)
        if isinstance(value, str) and key != "password":
            value = value.strip()
            data[key] = value
        if (
            not isinstance(value, str)
            or not rules.get("minLength", 1)
            <= len(value)
            <= rules.get("maxLength", 1000)
            or not re.fullmatch(rules.get("pattern", r"[\s\S]+"), value)
        ):
            if model == "Registration":
                invalid(
                    key, "Проверьте поле " + key, "3" if not any(data.values()) else "1"
                )
            fail(400, "Проверьте поле " + key)
    if model == "Registration":
        try:
            born = date.fromisoformat(data["birthDay"])
        except ValueError:
            invalid("birthDay", "Неверная дата")
        today = date.today()
        age = (
            today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        )
        if not 18 <= age <= 100 or born.isoformat() != data["birthDay"]:
            invalid("birthDay", "Допустимый возраст от 18 до 100 лет")


async def form_data(request: Request):
    async with request.form(max_files=1, max_fields=10) as form:
        data = dict(form)
        photo = data.pop("image", None)
        if photo:
            if not isinstance(photo, UploadFile) or photo.size > 2 * 1024**2:
                fail(400, "Допустимы JPG и PNG до 2 МБ")
            data["image"] = await photo.read()
        return data


def save_image(db, data, request, registration=False):
    if "image" not in data:
        return None
    try:
        with Image.open(io.BytesIO(data["image"]), formats=["JPEG", "PNG"]) as img:
            if img.width * img.height > 12000000:
                raise ValueError
            img.load()
            buf = io.BytesIO()
            img.convert("RGB").save(buf, "JPEG", quality=90)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        if registration:
            invalid("image", "Некорректное изображение")
        fail(400, "Некорректное изображение")
    path = "/media/" + secrets.token_hex(24)
    return db.execute(
        "INSERT INTO images(cdn_url,content) VALUES (%s,%s) RETURNING id",
        (path, buf.getvalue()),
    ).fetchone()["id"]


@app.get("/media/{key}")
def media(key: str):
    with connect() as db:
        row = db.execute(
            "SELECT content FROM images WHERE cdn_url=%s", ("/media/" + key,)
        ).fetchone()
        if not row:
            fail(404, "Изображение не найдено")
        return Response(bytes(row["content"]), media_type="image/jpeg")


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), 600000
    ).hex()


@app.post("/api/registration")
def register(request: Request, data=Depends(form_data)):
    validate(data, "Registration")
    salt = secrets.token_hex(16)
    hashed = salt + ":" + password_hash(data["password"], salt)
    try:
        with connect() as db:
            avatar = save_image(db, data, request, True)
            user = db.execute(
                """INSERT INTO users(username,first_name,last_name,phone,birth_day,password_hash,avatar_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id,username,status""",
                (
                    data["username"],
                    data["firstName"],
                    data["lastName"],
                    data["phone"],
                    data["birthDay"],
                    hashed,
                    avatar,
                ),
            ).fetchone()
            db.execute("INSERT INTO user_roles(user_id) VALUES (%s)", (user["id"],))
            return {"item": user}
    except psycopg.errors.UniqueViolation as exc:
        field = "phone" if "phone" in exc.diag.constraint_name else "username"
        invalid(field, "Значение уже занято", "2")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


@app.post("/api/login")
def login(data: dict):
    validate(data, "Login")
    with connect() as db:
        user = db.execute(
            "SELECT id,username,password_hash FROM users WHERE username=%s AND status='active'",
            (data["username"],),
        ).fetchone()
        salt, expected = (
            user.pop("password_hash").split(":") if user else ("00" * 16, "")
        )
        if not secrets.compare_digest(password_hash(data["password"], salt), expected):
            fail(401, "", "Invalid credentials.")
        token = secrets.token_urlsafe(32)
        db.execute(
            "INSERT INTO sessions(token_hash,user_id,expires_at) VALUES (%s,%s,now()+interval '24 hours')",
            (digest(token), user["id"]),
        )
        roles = db.execute(
            "SELECT role FROM user_roles WHERE user_id=%s", (user["id"],)
        )
        return dict(user, token=token, roles=[r["role"] for r in roles])


def current_user(x_auth_token: str = Header(default="")):
    with connect() as db:
        row = db.execute(
            """SELECT user_id FROM sessions JOIN users ON users.id=user_id
        WHERE token_hash=%s AND expires_at>now() AND status='active'""",
            (digest(x_auth_token),),
        ).fetchone()
        if not row:
            fail(
                403,
                "No API token provided or is not valid",
                "Необходимо авторизоваться",
            )
        return row["user_id"]


SELECT_POST = """SELECT p.id,title,description,p.content,author_id AS "authorId",
created_at AS "createdAt",i.id AS image_id,i.cdn_url
FROM posts p LEFT JOIN images i ON i.id=p.main_image_id """


def present(row, request):
    image = row.pop("image_id")
    path = row.pop("cdn_url")
    row["mainImage"] = (
        {"id": image, "cdnUrl": str(request.base_url).rstrip("/") + path}
        if image
        else None
    )
    return row


def fetch(db, post_id, request):
    row = db.execute(SELECT_POST + "WHERE p.id=%s", (post_id,)).fetchone()
    if not row:
        fail(404, "Такого поста не существует")
    return present(row, request)


@app.get("/api/posts")
def feed(request: Request, user=Depends(current_user)):
    with connect() as db:
        return [
            present(r, request)
            for r in db.execute(SELECT_POST + "ORDER BY created_at DESC,p.id DESC")
        ]


@app.get("/api/posts/{post_id}")
def get_post(post_id: int, request: Request, user=Depends(current_user)):
    with connect() as db:
        return fetch(db, post_id, request)


@app.post("/api/createPost")
def create(request: Request, user=Depends(current_user), data=Depends(form_data)):
    validate(data, "PostInput")
    with connect() as db:
        photo = save_image(db, data, request)
        row = db.execute(
            """INSERT INTO posts(title,description,content,author_id,main_image_id)
        VALUES (%s,%s,%s,%s,%s) RETURNING id""",
            (data["title"], data["description"], data["content"], user, photo),
        ).fetchone()
        return {"item": fetch(db, row["id"], request)}


def lock_own(db, post_id, user):
    row = db.execute(
        "SELECT author_id FROM posts WHERE id=%s FOR UPDATE", (post_id,)
    ).fetchone()
    if not row:
        fail(404, "Такого поста не существует")
    if row["author_id"] != user:
        fail(403, "Изменения доступны только автору")


@app.put("/api/posts/{post_id}")
def update(
    post_id: int, request: Request, user=Depends(current_user), data=Depends(form_data)
):
    validate(data, "PostInput")
    with connect() as db:
        lock_own(db, post_id, user)
        photo = save_image(db, data, request)
        db.execute(
            """UPDATE posts SET title=%s,description=%s,content=%s,
        main_image_id=COALESCE(%s,main_image_id) WHERE id=%s""",
            (data["title"], data["description"], data["content"], photo, post_id),
        )
        return fetch(db, post_id, request)


@app.delete("/api/posts/{post_id}", status_code=204)
def delete(post_id: int, user=Depends(current_user)):
    with connect() as db:
        lock_own(db, post_id, user)
        db.execute("DELETE FROM posts WHERE id=%s", (post_id,))
    return Response(status_code=204)
