import { expect, test, type Page } from '@playwright/test';

async function register(page: Page) {
  await page.goto('/register');
  await page.getByLabel('Full name').fill('Test Person');
  await page.getByLabel('Email').fill(`user${Date.now()}${Math.floor(Math.random() * 1000)}@example.com`);
  await page.getByLabel('Password').fill('a-long-passphrase');
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByRole('heading', { name: 'Projects', exact: true })).toBeVisible();
}

async function createProject(page: Page, name: string) {
  await page.getByLabel('Name').fill(name);
  await page.getByRole('button', { name: 'Create project' }).click();
  await expect(page.getByRole('heading', { name, level: 1 })).toBeVisible();
}

async function reviewExample(page: Page) {
  await page.getByText('Paste code').click();
  await page.getByRole('button', { name: 'Use an example' }).click();
  await page.getByRole('button', { name: 'Review code' }).click();
  await expect(page.getByRole('heading', { name: 'Read these files first' })).toBeVisible();
}

test('find problems, fix one, dismiss one, and see the history', async ({ page }) => {
  await register(page);
  await createProject(page, 'Shop');
  await page.getByRole('button', { name: 'Review code' }).click();
  await expect(page.getByText('Choose at least one .py or .zip file.')).toBeVisible();
  await reviewExample(page);
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Needs changes: 5 findings');

  // Open one finding on its line and dismiss it.
  await page.getByRole('link', { name: /Predictable random value/ }).click();
  await expect(page).toHaveURL(/#L15$/);
  await expect(page.locator('#L15')).toBeInViewport();
  const card = page.locator('#L15');
  await card.getByRole('button', { name: 'Dismiss' }).click();
  await card.getByLabel('Note').fill('Only used in a demo');
  await card.getByRole('button', { name: 'Dismiss finding' }).click();
  await expect(card.getByText('Only used in a demo')).toBeVisible();

  // Second review: the comparison with "is" is fixed, so 5 becomes 3 (one fixed, one dismissed).
  await page.getByRole('link', { name: 'Shop' }).click();
  await page.getByText('Paste code').click();
  await page.getByRole('button', { name: 'Use an example' }).click();
  const code = await page.getByLabel('Python code').inputValue();
  await page.getByLabel('Python code').fill(code.replace('row[0] is "admin"', 'row[0] == "admin"'));
  await page.getByRole('button', { name: 'Review code' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Needs changes: 3 findings');
  await expect(page.getByText('0 new, 1 fixed since the review before')).toBeVisible();
  await page.getByLabel('Show').selectOption('dismissed');
  await expect(page.getByRole('link', { name: /Predictable random value/ })).toBeVisible();

  await page.getByRole('link', { name: 'Shop' }).click();
  await expect(page.getByRole('heading', { name: 'Open findings in each review' })).toBeVisible();
  await page.getByRole('button', { name: 'Delete project' }).click();
  await page.getByRole('button', { name: 'Delete for good' }).click();
  await expect(page.getByText('No projects yet')).toBeVisible();
});

test('uploads files and reports the ones that are not Python', async ({ page }) => {
  await register(page);
  await createProject(page, 'Uploads');
  await page.getByLabel('Files to review').setInputFiles([
    { name: 'good.py', mimeType: 'text/plain', buffer: Buffer.from('x = 1') },
    { name: 'bad.py', mimeType: 'text/plain', buffer: Buffer.from('hello world') },
  ]);
  await page.getByRole('button', { name: 'Review code' }).click();
  await expect(page.getByText('1 file could not be read as Python')).toBeVisible();
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Passed');
});

test('signing out ends the session, and login failures are explained', async ({ page }) => {
  await register(page);
  await page.getByRole('button', { name: 'Sign out' }).click();
  await page.goto('/projects');
  await expect(page).toHaveURL(/login/);
  await page.getByLabel('Email').fill('nobody@example.com');
  await page.getByLabel('Password').fill('wrong-password');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByRole('alert')).toContainText('Email or password is incorrect.');
});

test('pages fit a phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await register(page);
  await createProject(page, 'Phone');
  const fits = async () => expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await fits();
  await reviewExample(page);
  await fits();
  await page.getByRole('link', { name: 'accounts.py', exact: true }).click();
  await expect(page.getByText('Secret written in the code')).toBeVisible();
  await fits();
  await page.goto('/rules');
  await expect(page.getByRole('heading', { name: 'How the risk score works' })).toBeVisible();
  await fits();
});
