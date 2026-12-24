# TopTest E2E

Тест проверяет регистрацию, авторизацию, создание публикации, переход к ленте и повторное открытие созданной публикации. При каждом запуске создается уникальная тестовая учетная запись и публикация в локальной БД.

До запуска должен работать Backend :8000 и Frontend :8080.

PowerShell в папке e2e:

```powershell
npm.cmd install
npx.cmd playwright install chromium
npm.cmd test 2>&1 | Tee-Object -FilePath e2e-results.txt
```

В Git добавляются исходники и package-lock.json, но не node_modules и не служебные папки.
