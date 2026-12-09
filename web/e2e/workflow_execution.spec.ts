import { test, expect } from '@playwright/test';

test.describe('Workflow Execution E2E', () => {
  test('navigates to Workflows tab cleanly', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    await page.goto('/?tab=workflows');
    await expect(page.locator('body')).toBeVisible();
    expect(errors).toEqual([]);
  });
});
