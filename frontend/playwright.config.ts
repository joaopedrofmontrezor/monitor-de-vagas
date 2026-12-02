import { defineConfig, devices } from "@playwright/test";

const PORTA = Number(process.env.E2E_PORTA ?? 3100);
const URL_EXTERNA = process.env.E2E_URL;
const NO_CI = Boolean(process.env.CI);

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  forbidOnly: NO_CI,
  retries: NO_CI ? 1 : 0,
  reporter: NO_CI ? [["list"], ["html", { open: "never" }]] : [["list"]],
  use: {
    baseURL: URL_EXTERNA ?? `http://localhost:${PORTA}`,
    locale: "pt-BR",
    timezoneId: "America/Sao_Paulo",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: URL_EXTERNA
    ? undefined
    : {
        command: `npm run build && npm run start -- --port ${PORTA}`,
        url: `http://localhost:${PORTA}/vagas`,
        timeout: 240_000,
        reuseExistingServer: !NO_CI,
        env: { API_URL: process.env.API_URL ?? "http://localhost:8000" },
      },
});
