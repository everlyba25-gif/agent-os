import { test, expect } from '@playwright/test';

test.describe('Kanban & Crew Flow E2E', () => {
  test('navigates to Kanban / Crews workspace without runtime errors', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    await page.goto('/?tab=kanban');
    await expect(page.locator('body')).toBeVisible();
    expect(errors).toEqual([]);
  });
});
