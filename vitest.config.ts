import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: {
    environment: 'node',
    // scripts/check-tests-run.mjs fails when a test file matches none of these.
    include: ['tests/**/*.test.ts', 'apps/renderer/src/engine/**/*.test.{ts,tsx}', 'packages/**/*.test.ts'],
    maxWorkers: 1,
    coverage: { reporter: ['text', 'json-summary'] },
  },
})
