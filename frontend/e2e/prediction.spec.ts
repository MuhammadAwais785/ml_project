import { expect, test } from '@playwright/test';

test('submits the form through the PHP API and renders the model prediction', async ({ page }) => {
  await page.goto('/');

  for (const input of await page.locator('form input[type="number"]').all()) {
    await input.fill('1');
  }
  for (const select of await page.locator('form select').all()) {
    await select.selectOption({ index: 1 });
  }

  const predictionResponse = page.waitForResponse(response => {
    const url = new URL(response.url());
    return url.pathname === '/api/predict' && response.request().method() === 'POST';
  });
  await page.getByRole('button', { name: 'Submit to PHP API' }).click();

  const response = await predictionResponse;
  expect(response.status()).toBe(200);
  const result = await response.json();
  expect(result.mode).toBe('real');
  expect([0, 1]).toContain(Number(result.prediction));
  await expect(page.locator('.result .prediction')).toContainText(
    /Result: (POSITIVE|NEGATIVE)/,
  );
  await expect(page.locator('.result')).toContainText('not a medical diagnosis');
});
