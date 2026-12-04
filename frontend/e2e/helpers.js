import { expect } from '@playwright/test';

export const API_BASE = process.env.E2E_API_URL || 'http://127.0.0.1:8000/api';

/**
 * Creates an isolated browser context authenticated as a specific role via the Login UI,
 * enabling multi-role switching (Admin, HR, Mentor, Intern) inside a single E2E test.
 */
export async function loginRoleContext(browser, username, password, expectedPathPart) {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto('/login');
  await page.getByLabel(/username or email/i).fill(username);
  await page.getByLabel(/password/i).fill(password);
  await page.getByRole('button', { name: /sign in to portal/i }).click();
  await expect(page).toHaveURL(new RegExp(expectedPathPart), { timeout: 15_000 });
  return { context, page };
}

/**
 * Direct API login helper for setting up deterministic data or asserting backend state.
 */
export async function apiLogin(request, username, password) {
  const res = await request.post(`${API_BASE}/auth/login/`, {
    data: { username, password },
  });
  expect(res.ok(), `API login failed for ${username}: ${res.status()}`).toBeTruthy();
  const body = await res.json();
  return body.access;
}
