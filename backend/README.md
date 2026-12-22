# TopTest · серверная часть

FastAPI, Python 3.12 и PostgreSQL 16. Единая спецификация API хранится в [docs/openapi.yaml](../docs/openapi.yaml). Сервер и Docker используют этот же файл.

## Запуск в Windows

Установите и откройте Docker Desktop с Linux-контейнерами. В PowerShell перейдите в каталог backend, где лежит compose.yaml. При первом запуске выполните команды ниже. Сохраните выбранный пароль для повторных запусков. Используйте отдельный пароль для учебной базы.

~~~powershell
$env:DB_PASSWORD = Read-Host "Пароль локальной базы TopTest"
docker compose up -d --build
docker compose ps
~~~

Откройте [Swagger UI](http://127.0.0.1:8000/docs). Для остановки выполните `docker compose down`. Данные остаются в томе Docker. Для повторного запуска в новом окне PowerShell укажите прежний пароль.

## Проверка через Swagger

В каждом методе нажимайте Try it out, заполняйте поля и нажимайте Execute.

1. POST /api/registration — укажите firstName Иван, lastName Петров, username student01, phone +79990000001, birthDay 2000-01-01, password Test123!. Это демонстрационные данные. При повторной регистрации меняйте логин и телефон. Поле image необязательно, снимите Send empty value для него.
2. POST /api/login — отправьте JSON `{"username":"student01","password":"Test123!"}`. Скопируйте значение token без кавычек, в Authorize вставьте его без Bearer. Сессия действует 24 часа.
3. POST /api/createPost — добавьте title, description и content. Лимиты составляют 40, 100 и 1000 символов. Можно прикрепить JPEG или PNG до 2 МБ. Сохраните item.id.
4. GET /api/posts — проверьте ленту. GET /api/posts/{post_id} открывает запись по её id.
5. PUT /api/posts/{post_id} заменяет текстовые поля. Без нового файла сохраняется прежнее изображение. DELETE /api/posts/{post_id} удаляет запись. Изменять и удалять может только автор.
6. Проверьте ответы 400 при неверных данных, 401 при ошибке входа, 403 без токена и 404 после удаления поста.

## Тесты

В каталоге backend при запущенном приложении выполните

~~~powershell
docker compose exec -e COVERAGE_FILE=/tmp/toptest.coverage api python -m coverage run --source=main -m unittest -v
docker compose exec -e COVERAGE_FILE=/tmp/toptest.coverage api python -m coverage report -m
~~~

Тесты создают отдельную временную схему и удаляют её после проверки. Результат контрольного прогона с PostgreSQL 16.2 и TestClient находится в tests.txt.

## Без Docker

Создайте пустую базу PostgreSQL с кодировкой UTF-8. В каталоге backend запустите PowerShell с Python 3.12. Укажите строку подключения вида postgresql://user:password@localhost:5432/toptest, заменив параметры своими.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DATABASE_URL = Read-Host "Строка подключения PostgreSQL"
.\.venv\Scripts\python.exe -m uvicorn main:app --port 8000
~~~

При первом старте таблицы создаются из schema.sql. В дополнение к ER-диаграмме images.content хранит байты JPEG. Изображения доступны по прямой ссылке. При замене или удалении поста старые файлы сохраняются. Используйте демонстрационные изображения. Проект предназначен для локального запуска.
