import { test, expect } from '@playwright/test';

test.describe('Chat Flow E2E', () => {
  test('renders main workspace and allows typing a chat message', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/Agent/i);
    const chatInput = page.locator('textarea, input[type="text"]').first();
    await expect(chatInput).toBeVisible({ timeout: 15000 });
    await chatInput.fill('Hello Agent-OS E2E');
    await expect(chatInput).toHaveValue('Hello Agent-OS E2E');
  });
});
