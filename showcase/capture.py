"""Capture the remaining screens to complete the showcase deck."""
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

        async def wait_root(timeout=35000):
            try:
                await page.wait_for_selector("#root", timeout=timeout)
            except Exception:
                pass
            for _ in range(40):
                try:
                    txt = (await page.inner_text("#root")).strip()
                    if txt and len(txt) > 15:
                        return
                except Exception:
                    pass
                await page.wait_for_timeout(600)

        # Vibe search with results
        await page.goto("http://localhost:3000/(tabs)/search", wait_until="domcontentloaded", timeout=60000)
        await wait_root()
        await page.wait_for_timeout(3500)
        ti = page.locator("input, textarea").first
        await ti.click()
        await ti.fill("warm brazilian sunset, acoustic, uplifting")
        await page.wait_for_timeout(400)
        await page.screenshot(path="/app/showcase/shots/02b_vibe_typed.png")
        print("saved 02b")
        # Find matches
        try:
            await page.get_by_text("Find matches", exact=False).first.click(timeout=4000)
        except Exception as e:
            print("click find err", e)
        await page.wait_for_timeout(22000)
        await page.screenshot(path="/app/showcase/shots/02c_vibe_results.png")
        print("saved 02c")

        # Docs HERO (via backend direct URL)
        ctx2 = await browser.new_context(viewport={"width": 1080, "height": 1350})
        page2 = await ctx2.new_page()
        await page2.goto("http://localhost:8001/api/docs/comercial", wait_until="domcontentloaded", timeout=60000)
        await page2.wait_for_timeout(2500)
        await page2.screenshot(path="/app/showcase/shots/11_doc_hero.png")
        print("saved doc hero")
        # Charts
        await page2.evaluate("document.querySelectorAll('.chart-figure')[2]?.scrollIntoView({block:'center'})")
        await page2.wait_for_timeout(1300)
        await page2.screenshot(path="/app/showcase/shots/11b_doc_chart1.png")
        print("saved chart1")
        await page2.evaluate("document.querySelectorAll('.chart-figure')[4]?.scrollIntoView({block:'center'})")
        await page2.wait_for_timeout(1300)
        await page2.screenshot(path="/app/showcase/shots/11c_doc_chart2.png")
        print("saved chart2")
        # Payback area chart - find one
        await page2.evaluate("document.querySelectorAll('.chart-figure[data-kind=\"area\"]')[0]?.scrollIntoView({block:'center'})")
        await page2.wait_for_timeout(1300)
        await page2.screenshot(path="/app/showcase/shots/11d_doc_area.png")
        print("saved area")

        # Brand studio with preview
        await page.goto("http://localhost:3000/brand-studio", wait_until="domcontentloaded", timeout=60000)
        await wait_root()
        await page.wait_for_timeout(3500)
        try:
            ti2 = page.locator("input").first
            await ti2.fill("Netflix")
        except Exception: pass
        await page.wait_for_timeout(400)
        try:
            await page.get_by_test_id("swatch-#FF2D92").click(timeout=2000)
        except Exception: pass
        await page.wait_for_timeout(400)
        try:
            await page.get_by_test_id("cover-deep-space").click(timeout=2000)
        except Exception: pass
        await page.wait_for_timeout(600)
        await page.screenshot(path="/app/showcase/shots/08b_studio_filled.png")
        print("saved studio filled")

        # Briefing detail
        await page.goto("http://localhost:3000/briefing/brf_001", wait_until="domcontentloaded", timeout=60000)
        await wait_root()
        await page.wait_for_timeout(5000)
        await page.screenshot(path="/app/showcase/shots/05b_briefing_detail.png")
        print("saved briefing detail")

        # Pitch email generator
        await page.goto("http://localhost:3000/pitch/trk_001", wait_until="domcontentloaded", timeout=60000)
        await wait_root()
        await page.wait_for_timeout(4500)
        await page.screenshot(path="/app/showcase/shots/12_pitch.png")
        print("saved pitch")

        # Calculator
        await page.goto("http://localhost:3000/calculator/trk_001?cut=15", wait_until="domcontentloaded", timeout=60000)
        await wait_root()
        await page.wait_for_timeout(4500)
        await page.screenshot(path="/app/showcase/shots/13_calc.png")
        print("saved calc")

        await browser.close()


asyncio.run(run())
print("ALL DONE")
