import { expect, test } from '@playwright/test'

// Cumulative Layout Shift on the first screen. The home hero used to jump ~22px when the
// Google web font arrived late (CLS 0.22 on phones); fonts are self-hosted and preloaded now,
// and the AI image / list placeholders reserve their real size.
test.describe('layout stability', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true })

  for (const route of ['/', '/ai', '/clinic', '/doctors']) {
    test(`${route} does not shift while loading`, async ({ page }) => {
      await page.addInitScript(() => {
        ;(window as unknown as { __cls: number }).__cls = 0
        new PerformanceObserver((list) => {
          for (const entry of list.getEntries() as unknown as Array<{ value: number; hadRecentInput: boolean }>) {
            if (!entry.hadRecentInput) (window as unknown as { __cls: number }).__cls += entry.value
          }
        }).observe({ type: 'layout-shift', buffered: true })
      })
      await page.goto(route)
      await expect(page.locator('h1').first()).toBeVisible()
      await page.waitForTimeout(2500)
      const cls = await page.evaluate(() => (window as unknown as { __cls: number }).__cls)
      expect(cls).toBeLessThan(0.05)
    })
  }
})
