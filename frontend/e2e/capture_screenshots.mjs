import { chromium } from '@playwright/test';

const mode = process.argv[2] || 'before';
const outDir = 'C:/Users/ALEENA/.gemini/antigravity/brain/91999955-93b5-421b-bde7-99a95945d726';
const baseUrl = process.env.E2E_BASE_URL || 'http://127.0.0.1:5173';

const browser = await chromium.launch();

async function loginAdmin(page) {
  await page.goto(`${baseUrl}/login`, { waitUntil: 'networkidle' });
  await page.getByLabel(/username or email/i).fill('admin');
  await page.getByLabel(/password/i).fill('admin123');
  await page.getByRole('button', { name: /sign in to portal/i }).click();
  await page.waitForURL(/\/admin\/dashboard/, { timeout: 20000 });
  await page.waitForLoadState('networkidle');
}

try {
  // Desktop 1440x900
  const desktopCtx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const desktopPage = await desktopCtx.newPage();
  await loginAdmin(desktopPage);
  await desktopPage.goto(`${baseUrl}/admin/structures`, { waitUntil: 'networkidle' });
  await desktopPage.waitForSelector('table', { timeout: 15000 }).catch(() => {});
  await desktopPage.waitForTimeout(500);
  await desktopPage.screenshot({ path: `${outDir}/${mode}-desktop.png`, fullPage: false });
  await desktopCtx.close();

  // Mobile 390x844 (with sidebar drawer open so we clearly see sidebar accordion + responsive UI)
  const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mobilePage = await mobileCtx.newPage();
  await loginAdmin(mobilePage);
  await mobilePage.goto(`${baseUrl}/admin/structures`, { waitUntil: 'networkidle' });
  await mobilePage.waitForTimeout(400);
  await mobilePage.screenshot({ path: `${outDir}/${mode}-mobile-page.png`, fullPage: false });
  const menuBtn = mobilePage.getByRole('button', { name: /toggle navigation/i });
  if (await menuBtn.isVisible()) {
    await menuBtn.click();
    await mobilePage.waitForTimeout(350);
  }
  await mobilePage.screenshot({ path: `${outDir}/${mode}-mobile-sidebar.png`, fullPage: false });
  await mobileCtx.close();

  console.log(`Captured ${mode} screenshots successfully!`);
} finally {
  await browser.close();
}
