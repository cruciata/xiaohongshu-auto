import asyncio
import re
from pathlib import Path
from playwright.async_api import async_playwright

TARGET_URL = "https://www.xiaohongshu.com/notification"
USER_DATA_DIR = str(Path.home() / ".xiaohongshu_auto_responder")


def extract_age_minutes(text: str):
    if not text:
        return None
    content = text.replace("\n", " ")
    if "刚刚" in content:
        return 0
    m = re.search(r"(\d+)\s*分钟前", content)
    if m:
        return int(m.group(1))
    h = re.search(r"(\d+)\s*小时前", content)
    if h:
        return int(h.group(1)) * 60
    if "昨天" in content or "天前" in content:
        return 24 * 60
    return None


async def open_popup(page):
    # 先走布局回退点击（你页面上最稳定）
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
    await page.wait_for_timeout(1000)
    return clicked


async def main():
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,
            args=["--disable-blink-features=AutomationControlled", "--no-first-run", "--no-default-browser-check"],
        )

        page = await context.new_page()
        page.set_default_timeout(12000)

        print("[STEP] 打开通知页...")
        await page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(1500)

        print("[STEP] 尝试点击右侧缩略图进入弹窗...")
        clicked = await open_popup(page)
        print(f"[INFO] 缩略图点击结果: {clicked}")

        # 等待弹窗主体
        await page.wait_for_selector("#noteContainer", timeout=10000)

        # 候选评论块
        blocks = await page.query_selector_all("#noteContainer .comment-item, #noteContainer .interaction-item, #noteContainer [class*='comment']")
        print(f"[INFO] 评论块候选数量: {len(blocks)}")

        result = []
        seen = set()
        for idx, block in enumerate(blocks, 1):
            full_text = (await block.text_content() or "").strip()
            if not full_text:
                continue

            # 已回复过滤（含“作者”）
            if "作者" in full_text:
                continue

            # 时间过滤（最近一小时）
            age = extract_age_minutes(full_text)
            if age is None or age > 60:
                continue

            # 评论文本优先取 interaction-content，否则取块文本前段
            text_el = await block.query_selector(".interaction-content, .comment-text, .content")
            if text_el:
                text = (await text_el.text_content() or "").strip()
            else:
                text = full_text[:120].replace("\n", " ")

            # 去掉明显的按钮文案噪声
            text = re.sub(r"\s+(赞|回复|发送|取消)\s*", " ", text).strip()
            if not text:
                continue

            key = (age, text)
            if key in seen:
                continue
            seen.add(key)
            result.append({"index": idx, "age_minutes": age, "text": text})

        print(f"\n[RESULT] 判定为需要回复的评论数: {len(result)}")
        if not result:
            print("[RESULT] 当前无候选")
        else:
            for item in result:
                print(f"- [{item['index']}] {item['age_minutes']} 分钟前 | {item['text']}")

        await context.close()


if __name__ == "__main__":
    asyncio.run(main())
