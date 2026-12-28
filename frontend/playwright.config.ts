import { defineConfig, devices } from '@playwright/test';

// Runs against a running app (see README, "Tests"). Each test creates its own account.
export default defineConfig({
  testDir: 'e2e',
  workers: 2,
  use: { baseURL: process.env.BASE_URL ?? 'http://localhost:5173', screenshot: 'only-on-failure' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
