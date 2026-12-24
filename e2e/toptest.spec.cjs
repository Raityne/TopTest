const { test, expect } = require('@playwright/test');
const { randomInt, randomUUID } = require('node:crypto');

test('TopTest: registration, login, publish, feed, post', async ({ page }) => {
  const suffix = randomUUID().replace(/-/g, '').slice(0, 10);
  const title = 'E2E TopTest ' + suffix;
  const username = 'E2E' + suffix;
  const password = 'TestE2e7!';
  const body = 'Публикация для автоматической проверки.';
  await page.goto('http://localhost:8080/');
  await page.getByRole('link', { name: 'Зарегистрироваться' }).click();
  for (const [field, value] of Object.entries({
    firstName: 'Тест', lastName: 'Пользователь', username, password,
    phone: '+7999' + String(randomInt(10000000)).padStart(7, '0'),
    birthDay: '2000-01-01'
  })) await page.locator('input[name="' + field + '"]').fill(value);
  await page.getByRole('button', { name: 'Создать аккаунт' }).click();
  await expect(page).toHaveURL(/#(login|feed)$/);
  if (page.url().endsWith('#feed')) await page.getByText('Выйти', { exact: true }).click();
  await expect(page).toHaveURL(/#login$/);
  await page.locator('input[name="username"]').fill(username);
  await page.locator('input[name="password"]').fill(password);
  await page.getByRole('button', { name: 'Войти', exact: true }).click();
  await expect(page).toHaveURL(/#feed$/);
  await page.locator('a[href="#new"]').click();
  await page.locator('input[name="title"]').fill(title);
  await page.locator('input[name="description"]').fill('Проверка TopTest');
  await page.locator('textarea[name="content"]').fill(body);
  await page.getByRole('button', { name: 'Опубликовать' }).click();
  await expect(page).toHaveURL(/#post\/[0-9]+$/);
  const detail = page.url();
  await page.getByRole('link', { name: 'К ленте' }).click();
  await page.locator('a.card').filter({ hasText: title }).click();
  await expect(page).toHaveURL(detail);
  await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible();
  await expect(page.locator('article')).toContainText(body);
});
