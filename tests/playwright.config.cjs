const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testDir: '.',
  testMatch: '**/*.spec.cjs',
  workers: 1,
  timeout: 30000,
  reporter: [
    ['list'],
    ['allure-playwright', { resultsDir: 'allure-results', detail: false }]
  ],
  use: { browserName: 'chromium', headless: true }
});
