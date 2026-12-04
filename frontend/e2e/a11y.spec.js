import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { loginRoleContext } from './helpers';

test.describe('Accessibility Sweep (axe-core WCAG 2.1 AA — NF-01)', () => {
  test('Login page has zero critical/serious axe accessibility violations', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByRole('button', { name: /sign in to portal/i })).toBeVisible();
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();
    const severe = results.violations.filter((v) => ['critical', 'serious'].includes(v.impact));
    expect(severe, JSON.stringify(severe, null, 2)).toEqual([]);
  });

  test('Role dashboards (Admin, HR, Mentor, Intern) have zero critical/serious axe violations', async ({
    browser,
  }) => {
    const roles = [
      { user: 'admin', pass: 'admin123', path: '/admin/dashboard' },
      { user: 'hr_manager', pass: 'hr123', path: '/hr/dashboard' },
      { user: 'lead_mentor', pass: 'mentor123', path: '/mentor/dashboard' },
      { user: 'intern_emma', pass: 'intern123', path: '/intern/dashboard' },
    ];

    for (const r of roles) {
      const { context, page } = await loginRoleContext(browser, r.user, r.pass, r.path);
      await page.waitForLoadState('networkidle');
      const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa'])
        .analyze();
      const severe = results.violations.filter((v) => ['critical', 'serious'].includes(v.impact));
      expect(severe, `Axe violations on ${r.path}: ${JSON.stringify(severe, null, 2)}`).toEqual([]);
      await context.close();
    }
  });

  test('Collapsible Sidebar keyboard navigation & Internship Structure 8-column table pass WCAG AA axe scan', async ({
    browser,
  }) => {
    const { context, page } = await loginRoleContext(browser, 'admin', 'admin123', '/admin/dashboard');
    await page.goto('/admin/structures');
    await page.waitForLoadState('networkidle');

    // Verify 8-column table headers
    for (const col of ['Department', 'Description', 'Source', 'Total Duration', 'Projects', 'Actual Progress', 'Created Date', 'Actions']) {
      await expect(page.locator('table thead th', { hasText: col }).first()).toBeVisible();
    }

    // Verify keyboard toggling on Sidebar accordion button (Enter/Space + ArrowDown)
    const hrGroupBtn = page.getByRole('button', { name: /hr module/i });
    await hrGroupBtn.focus();
    await page.keyboard.press('Enter');
    await expect(hrGroupBtn).toHaveAttribute('aria-expanded', 'true');
    await page.keyboard.press('ArrowDown');

    // Run axe-core WCAG 2.1 AA scan
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();
    const severe = results.violations.filter((v) => ['critical', 'serious'].includes(v.impact));
    expect(severe, `Axe violations on /admin/structures: ${JSON.stringify(severe, null, 2)}`).toEqual([]);
    await context.close();
  });
});
