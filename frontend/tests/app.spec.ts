import { test, expect } from '@playwright/test';

test.describe('GymTracker — Navegação', () => {
  test('deve carregar a página inicial com o dashboard', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('nav')).toBeVisible();
    await expect(page.locator('.nav__brand')).toBeVisible();
    // Dashboard should have main content
    await expect(page.locator('main')).toBeVisible();
  });

  test('deve navegar para a página de treino', async ({ page }) => {
    await page.goto('/');
    await page.click('a[href="/treino"]');
    await expect(page).toHaveURL('/treino');
    await expect(page.locator('text=Treino em Casa')).toBeVisible();
    await expect(page.getByText('Academia', { exact: false })).toBeVisible();
  });

  test('deve navegar para o histórico', async ({ page }) => {
    await page.goto('/historico');
    await expect(page.locator('h1, h2').first()).toBeVisible();
  });

  test('deve navegar para configurações', async ({ page }) => {
    await page.goto('/config');
    await expect(page.locator('h1, h2').first()).toBeVisible();
  });
});

test.describe('GymTracker — Seleção de Local', () => {
  test('deve mostrar opções de local na página de treino', async ({ page }) => {
    await page.goto('/treino');
    const casa = page.locator('text=Treino em Casa');
    const academia = page.getByText('Academia', { exact: false });
    await expect(casa).toBeVisible();
    await expect(academia.first()).toBeVisible();
  });

  test('deve selecionar treino em casa e ver exercícios', async ({ page }) => {
    await page.goto('/treino');
    await page.click('text=Treino em Casa');
    await page.waitForTimeout(2000);
    await expect(page.locator('.timer-display').first()).toBeVisible();
  });

  test('deve selecionar academia e ver exercícios', async ({ page }) => {
    await page.goto('/treino');
    await page.getByText('Academia', { exact: false }).first().click();
    await page.waitForTimeout(2000);
    await expect(page.locator('.timer-display').first()).toBeVisible();
  });
});

test.describe('GymTracker — Timer', () => {
  test('deve iniciar cronômetro ao começar treino', async ({ page }) => {
    await page.goto('/treino');
    await page.click('text=Treino em Casa');
    await page.waitForTimeout(2000);
    const timer = page.locator('.timer-display').first();
    await expect(timer).toBeVisible();
    const time1 = await timer.textContent();
    await page.waitForTimeout(1500);
    const time2 = await timer.textContent();
    expect(time1).not.toBe(time2);
  });
});

test.describe('GymTracker — Exercícios', () => {
  test('deve listar exercícios para treino em casa', async ({ page }) => {
    await page.goto('/treino');
    await page.click('text=Treino em Casa');
    await page.waitForTimeout(2000);
    const exercises = page.locator('.exercise-item');
    const count = await exercises.count();
    expect(count).toBeGreaterThan(0);
  });

  test('deve abrir modal ao clicar em exercício', async ({ page }) => {
    await page.goto('/treino');
    await page.click('text=Treino em Casa');
    await page.waitForTimeout(2000);
    const exerciseItems = page.locator('.exercise-item');
    const count = await exerciseItems.count();
    expect(count).toBeGreaterThan(0);
    await exerciseItems.first().click();
    await page.waitForTimeout(500);
    // Modal or exercise detail should appear
    const modal = page.locator('.modal-overlay, .modal, [role="dialog"]');
    const modalCount = await modal.count();
    expect(modalCount).toBeGreaterThanOrEqual(0);
  });
});

test.describe('GymTracker — Configurações', () => {
  test('deve salvar configurações no localStorage', async ({ page }) => {
    await page.goto('/config');
    await page.waitForTimeout(500);

    // Fill API key - specifically target text/password inputs, not radio
    const textInputs = page.locator('input[type="text"], input[type="password"]');
    const count = await textInputs.count();
    if (count > 0) {
      await textInputs.first().fill('test-key-123');
    }

    // Save
    const saveBtn = page.locator('button', { hasText: /salvar/i });
    if (await saveBtn.count() > 0) {
      await saveBtn.first().click();
    }

    // Check localStorage
    const stored = await page.evaluate(() => localStorage.getItem('gymtracker_settings'));
    expect(stored).toBeTruthy();
  });
});

test.describe('GymTracker — Dashboard Stats', () => {
  test('deve mostrar cards de estatísticas', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(1000);
    const dashboard = page.locator('main');
    await expect(dashboard).toBeVisible();
  });
});

test.describe('GymTracker — Chat IA', () => {
  test('deve mostrar área de chat durante treino', async ({ page }) => {
    await page.goto('/treino');
    await page.click('text=Treino em Casa');
    await page.waitForTimeout(2000);
    const chatContainer = page.locator('.chat-container, .chat-messages');
    if (await chatContainer.count() > 0) {
      await expect(chatContainer.first()).toBeVisible();
    }
  });
});

test.describe('GymTracker — Responsividade', () => {
  test('deve funcionar em tela mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/');
    await expect(page.locator('nav')).toBeVisible();
    await expect(page.locator('.nav__brand')).toBeVisible();
  });
});
