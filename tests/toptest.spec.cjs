const { test, expect } = require('@playwright/test');
const { randomInt, randomUUID } = require('node:crypto');

const account = () => ({
  firstName: 'Тест',
  lastName: 'Пользователь',
  username: 'E2E' + randomUUID().replace(/-/g, '').slice(0, 10),
  phone: '+7999' + String(randomInt(10000000)).padStart(7, '0'),
  birthDay: '2000-01-01',
  password: 'TestE2e7!'
});
const publication = () => ({
  title: 'E2E TopTest ' + randomUUID().slice(0, 8),
  description: 'Проверка TopTest',
  content: 'Публикация для автоматической проверки.'
});

async function register(page, user) {
  await page.goto('http://localhost:8080/');
  await page.getByRole('link', { name: 'Зарегистрироваться' }).click();
  for (const [field, value] of Object.entries(user)) {
    await page.locator('input[name="' + field + '"]').fill(value);
  }
  const response = page.waitForResponse(r =>
    new URL(r.url()).pathname === '/api/registration' && r.request().method() === 'POST'
  );
  await page.getByRole('button', { name: 'Создать аккаунт' }).click();
  expect((await response).status()).toBe(200);
  await expect(page).toHaveURL(/#(login|feed)$/);
}
async function login(page, user) {
  if (page.url().endsWith('#feed')) {
    await page.getByText('Выйти', { exact: true }).click();
  }
  await expect(page).toHaveURL(/#login$/);
  await page.locator('input[name="username"]').fill(user.username);
  await page.locator('input[name="password"]').fill(user.password);
  const response = page.waitForResponse(r =>
    new URL(r.url()).pathname === '/api/login' && r.request().method() === 'POST'
  );
  await page.getByRole('button', { name: 'Войти', exact: true }).click();
  expect((await response).status()).toBe(200);
  await expect(page).toHaveURL(/#feed$/);
  await expect(page.getByRole('heading', { name: 'Лента публикаций' })).toBeVisible();
}
async function signedIn(page) {
  const user = account();
  await test.step('Создать отдельный тестовый аккаунт', () => register(page, user));
  await test.step('Войти в тестовый аккаунт', () => login(page, user));
}
async function createPost(page, post) {
  await page.locator('a[href="#new"]').click();
  await page.locator('input[name="title"]').fill(post.title);
  await page.locator('input[name="description"]').fill(post.description);
  await page.locator('textarea[name="content"]').fill(post.content);
  const response = page.waitForResponse(r =>
    new URL(r.url()).pathname === '/api/createPost' && r.request().method() === 'POST'
  );
  await page.getByRole('button', { name: 'Опубликовать' }).click();
  expect((await response).status()).toBe(200);
  await expect(page).toHaveURL(/#post\/[0-9]+$/);
  await expect(page.getByRole('heading', { name: post.title, exact: true })).toBeVisible();
}
async function feedCard(page, post) {
  await page.getByRole('link', { name: 'К ленте' }).click();
  await expect(page).toHaveURL(/#feed$/);
  const card = page.locator('a.card').filter({ hasText: post.title });
  await expect(card).toBeVisible();
  await expect(card).toContainText(post.description);
  return card;
}

test('01. Регистрация нового пользователя', async ({ page }) => {
  await test.step('Заполнить форму и получить HTTP 200', () => register(page, account()));
});

test('02. Вход в аккаунт и открытие ленты', async ({ page }) => {
  const user = account();
  await test.step('Подготовить пользователя', () => register(page, user));
  await test.step('Выполнить вход и проверить ленту', () => login(page, user));
});

test('03. Создание новой публикации', async ({ page }) => {
  await signedIn(page);
  const post = publication();
  await test.step('Опубликовать пост и проверить страницу', () => createPost(page, post));
  await expect(page.locator('article')).toContainText(post.content);
});

test('04. Лента содержит созданную публикацию', async ({ page }) => {
  await signedIn(page);
  const post = publication();
  await test.step('Подготовить публикацию', () => createPost(page, post));
  await test.step('Вернуться в ленту и найти свою карточку', () => feedCard(page, post));
});

test('05. Открытие страницы поста из ленты', async ({ page }) => {
  await signedIn(page);
  const post = publication();
  await test.step('Подготовить публикацию', () => createPost(page, post));
  const detail = page.url();
  const card = await test.step('Найти запись в ленте', () => feedCard(page, post));
  await test.step('Открыть запись и проверить URL, заголовок и текст', async () => {
    await card.click();
    await expect(page).toHaveURL(detail);
    await expect(page.getByRole('heading', { name: post.title, exact: true })).toBeVisible();
    await expect(page.locator('article')).toContainText(post.content);
  });
});
