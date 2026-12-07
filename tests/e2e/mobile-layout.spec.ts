import { expect, test } from '@playwright/test'

const routes = [
  '/',
  '/clinic',
  '/clinic/services',
  '/doctors',
  '/prices',
  '/research',
  '/education',
  '/ai',
  '/contacts',
]

test.describe('mobil sahifa tuzilishi', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true })

  test('menyuda bo‘limlar yig‘ilgan va ochib yopiladi', async ({ page }) => {
    await page.goto('/')

    const menu = page.getByRole('button', { name: /menyu|menu/i })
    await menu.click()

    const clinicToggle = page.getByRole('button', { name: /klinika|clinic/i })
    await expect(clinicToggle).toHaveAttribute('aria-expanded', 'false')
    await expect(page.locator('a[href="/clinic/services"]')).toBeHidden()

    await clinicToggle.click()
    await expect(clinicToggle).toHaveAttribute('aria-expanded', 'true')
    await expect(page.locator('a[href="/clinic/services"]')).toBeVisible()
  })

  for (const route of routes) {
    test(`${route} gorizontal scroll chiqarmaydi`, async ({ page }) => {
      await page.goto(route)
      // Inner pages are lazy-loaded: wait for the page's own heading, otherwise the
      // measurement can run before the content (and any overflow it causes) exists.
      await expect(page.locator('h1').first()).toBeVisible()
      await page.waitForTimeout(400)

      // The configured viewport (390), not window.innerWidth: on an emulated phone the
      // browser widens innerWidth to fit overflowing content, which hid a 2px overflow.
      const documentWidth = await page.evaluate(() => document.documentElement.scrollWidth)

      expect(documentWidth).toBeLessThanOrEqual(390)
    })
  }
})
