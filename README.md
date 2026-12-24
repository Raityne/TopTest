# TopTest

Учебный проект Академии ТОП.

## Описание проекта

TopTest — веб-приложение для создания, публикации
и просмотра пользовательских постов.

## Функционал

- Регистрация пользователей
- Авторизация пользователей
- Создание постов
- Редактирование постов
- Удаление постов
- Просмотр ленты публикаций
- Валидация данных

## Технологии

- Backend — Python, FastAPI
- Frontend — HTML, CSS, JavaScript
- База данных — PostgreSQL
- Документация API — Swagger
- Контроль версий — Git, GitHub
- Управление проектом — Jira
- Проектирование интерфейса — Figma

## Ветки репозитория

- main — стабильная версия
- develop — основная разработка
- backend — серверная часть
- frontend — клиентская часть
- docs — документация

## Статус проекта

[Реализованы серверная часть, интерфейс и база данных. Тестирование завершено: 10 из 10 юнит-тестов пройдены, покрытие — 97 %, E2E-тест пройден успешно. Проект готов к демонстрации.](https://github.com/Raityne/TopTest/edit/main/README.md)

## Backend

[API and PostgreSQL setup](backend/README.md) | [Swagger](docs/openapi.yaml) | [Tests](backend/tests.txt) | [PlantUML](docs/sequence)

## Запуск приложения в Windows

1. Откройте Docker Desktop. В PowerShell из корня проекта выполните

~~~powershell
cd backend
$env:DB_PASSWORD = Read-Host "Пароль локальной базы TopTest"
docker compose up -d --build
docker compose ps
~~~

2. При повторном запуске используйте прежний пароль базы. Проверьте [Swagger UI](http://localhost:8000/docs).
3. Запустите [frontend/start.cmd](frontend/start.cmd) и оставьте окно открытым. Откройте [TopTest](http://localhost:8080).
4. Зарегистрируйтесь, войдите и создайте публикацию. Откроется страница нового поста.

[Интерфейс](frontend/README.md) · [ER-диаграмма](docs/ER-diagram.png) · [DBML](docs/TopTest.dbml) · [Схема PostgreSQL](backend/schema.sql)
