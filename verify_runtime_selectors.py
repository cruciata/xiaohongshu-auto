import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

TARGET_URL = "https://www.xiaohongshu.com/notification"
USER_DATA_DIR = str(Path.home() / ".xiaohongshu_auto_responder")

THUMB_SELECTORS = [
    ".interaction-item img",
    ".interaction-item picture img",
    ".interaction-item [class*='cover'] img",
    ".interaction-item [class*='image'] img",
]

REPLY_ICON_SELECTOR = "button:has(svg.reply-icon), .reply-btn, .reply-button, .reply-icon, svg.reply-icon"
INPUT_SELECTOR = "p#content-textarea.content-input, p#content-textarea, .content-input[contenteditable='true'], [contenteditable='true'].content-input, textarea.comment-input, .comment-input, .reply-input"
SUBMIT_SELECTOR = "#noteContainer > div.interaction-container > div.interactions.engage-bar > div > div > div.bottom > div > div.right-btn-area > button.btn.submit.gray, #noteContainer > div.interaction-container > div.interactions.engage-bar > div > div > div.bottom > div > div.right-btn-area > button.btn.submit, button.submit, .send-btn, .reply-submit, .submit-button"
SUCCESS_TEXT = "text=评论成功"


async def main():
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = await context.new_page()
        page.set_default_timeout(10000)

        print("[1] 打开通知页...")
        await page.goto(TARGET_URL, wait_until="networkidle")

        print("[2] 检查缩略图候选...")
        found_thumb = False
        for s in THUMB_SELECTORS:
            n = await page.locator(s).count()
            print(f"    {s} -> {n}")
            if n > 0 and not found_thumb:
                found_thumb = True
                await page.locator(s).first.scroll_into_view_if_needed()
                await page.locator(s).first.click()
                await page.wait_for_timeout(1200)

        if not found_thumb:
            print("    未命中预设缩略图选择器，尝试布局回退点击...")
            clicked = await page.evaluate("""
            () => {
              const rows = Array.from(document.querySelectorAll('div, li, section'))
                .filter(el => {
                  const text = (el.innerText || '').trim();
                  return text.includes('评论') || text.includes('收藏') || text.includes('赞') || text.includes('分钟前');
                });
              for (const row of rows) {
                const imgs = row.querySelectorAll('img');
                if (!imgs.length) continue;
                let target = null;
                let maxRight = -1;
                imgs.forEach(img => {
                  const r = img.getBoundingClientRect();
                  if (r.width > 20 && r.height > 20 && r.right > maxRight) {
                    maxRight = r.right;
                    target = img;
                  }
                });
                if (target) {
                  target.click();
                  return true;
                }
              }
              return false;
            }
            """)
            print(f"    回退点击: {clicked}")
            await page.wait_for_timeout(1200)

        print("[3] 检查弹窗内关键元素...")
        reply_icons = await page.locator(REPLY_ICON_SELECTOR).count()
        inputs = await page.locator(INPUT_SELECTOR).count()
        submits = await page.locator(SUBMIT_SELECTOR).count()
        print(f"    reply-icon: {reply_icons}")
        print(f"    input: {inputs}")
        print(f"    submit: {submits}")

        print("[4] 只做无害发送链路检查（不提交）...")
        if reply_icons > 0:
            try:
                await page.locator(REPLY_ICON_SELECTOR).first.click()
                await page.wait_for_timeout(500)
                print("    可点击回复按钮: 是")
            except Exception as e:
                print(f"    可点击回复按钮: 否 ({e})")
        else:
            print("    可点击回复按钮: 否（未找到）")

        if inputs > 0:
            try:
                await page.locator(INPUT_SELECTOR).first.click()
                await page.locator(INPUT_SELECTOR).first.fill("自动化验证")
                await page.wait_for_timeout(300)
                print("    可输入回复框: 是")
            except Exception as e:
                print(f"    可输入回复框: 否 ({e})")
        else:
            print("    可输入回复框: 否（未找到）")

        if submits > 0:
            try:
                enabled = await page.locator(SUBMIT_SELECTOR).first.is_enabled()
                print(f"    发送按钮可用: {enabled}")
            except Exception as e:
                print(f"    发送按钮可用: 检测失败 ({e})")
        else:
            print("    发送按钮可用: 否（未找到）")

        success_tips = await page.locator(SUCCESS_TEXT).count()
        print(f"[5] 当前页面“评论成功”提示数量: {success_tips}")

        await page.wait_for_timeout(1000)
        await context.close()


if __name__ == "__main__":
    asyncio.run(main())
