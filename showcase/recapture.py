"""Recapture scenes that need work: pitch (fill form) and a cleaner briefing."""
import asyncio
from playwright.async_api import async_playwright

W, H = 780, 1688


async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True, executable_path="/root/bin/chromium",
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        ctx = await browser.new_context(viewport={"width": W, "height": H})
        page = await ctx.new_page()

        async def wait_root():
            try:
                await page.wait_for_selector("#root", timeout=30000)
            except Exception:
                pass
            for _ in range(30):
                try:
                    t = (await page.inner_text("#root")).strip()
                    if t and len(t) > 15: return
                except Exception: pass
                await page.wait_for_timeout(600)

        # Pitch — fill form and generate
        await page.goto("http://localhost:3000/pitch/trk_001", wait_until="domcontentloaded", timeout=60000)
        await wait_root()
        await page.wait_for_timeout(3500)
        try:
            inputs = page.locator("input")
            n = await inputs.count()
            print("inputs:", n)
            if n >= 1: await inputs.nth(0).fill("Wieden+Kennedy")
            if n >= 2: await inputs.nth(1).fill("New Fall Campaign — 30s spot")
            if n >= 3: await inputs.nth(2).fill("Ayla")
        except Exception as e:
            print("fill err", e)
        await page.wait_for_timeout(600)
        # click generate pitch
        try:
            await page.get_by_text("Generate pitch", exact=False).first.click(timeout=4000)
        except Exception as e:
            print("click err", e)
        # wait long for Claude
        await page.wait_for_timeout(22000)
        await page.screenshot(path="/app/showcase/shots/12_pitch.png")
        print("saved pitch with content")

        # Calculator with values
        await page.goto("http://localhost:3000/calculator/trk_001?cut=15", wait_until="domcontentloaded", timeout=60000)
        await wait_root()
        await page.wait_for_timeout(5000)
        await page.screenshot(path="/app/showcase/shots/13_calc.png")
        print("saved calc")

        await browser.close()


asyncio.run(run())
