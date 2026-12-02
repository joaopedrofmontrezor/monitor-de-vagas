import { expect, test } from "@playwright/test";

const VAGA_SEMEADA = "Estágio em Python (vaga do teste E2E)";

test("cadastro → login → perfil → vagas", async ({ page }) => {
  const email = `e2e-${Date.now()}@exemplo.com`;
  const senha = "senha-do-teste-e2e";

  await test.step("cria a conta", async () => {
    await page.goto("/cadastro");
    await page.getByLabel("E-mail").fill(email);
    await page.getByLabel("Senha (mínimo de 8 caracteres)").fill(senha);
    await page.getByLabel("Repita a senha").fill(senha);
    await page.getByRole("button", { name: "Criar conta" }).click();
    await expect(page).toHaveURL(/\/login\?cadastro=ok/);
  });

  await test.step("entra e cai no perfil", async () => {
    await page.getByLabel("E-mail").fill(email);
    await page.getByLabel("Senha").fill(senha);
    await page.getByRole("button", { name: "Entrar" }).click();
    await expect(page).toHaveURL(/\/perfil$/);
    await expect(page.getByText(`Você entrou como ${email}.`)).toBeVisible();
  });

  await test.step("salva o perfil", async () => {
    const palavras = page.getByRole("textbox", { name: "Palavras-chave" });
    await palavras.fill("python");
    await palavras.press("Enter");
    await page.getByLabel("Cidade").fill("sp");
    await page.getByRole("button", { name: "Salvar perfil" }).click();
    await expect(page.getByRole("status")).toContainText("Perfil salvo");
    await expect(page.getByLabel("Cidade")).toHaveValue("São Paulo - SP");
  });

  await test.step("acha a vaga semeada na lista", async () => {
    await page.getByRole("link", { name: "Vagas", exact: true }).click();
    await expect(page).toHaveURL(/\/vagas/);
    await page.getByLabel("Buscar no título").fill("teste E2E");
    await page.getByRole("button", { name: "Buscar" }).click();
    await expect(page.getByRole("article").filter({ hasText: VAGA_SEMEADA })).toBeVisible();
  });
});
