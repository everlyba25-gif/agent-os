import { test, expect } from '@playwright/test';

test.describe('Spaces & Documents E2E', () => {
  test('navigates to Spaces/Documents workspace cleanly', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    await page.goto('/?tab=spaces');
    await expect(page.locator('body')).toBeVisible();
    expect(errors).toEqual([]);
  });
});
