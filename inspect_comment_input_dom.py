import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

TARGET_URL = "https://www.xiaohongshu.com/notification"
USER_DATA_DIR = str(Path.home() / ".xiaohongshu_auto_responder")

async def main():
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = await context.new_page()
        page.set_default_timeout(15000)

        await page.goto(TARGET_URL, wait_until="networkidle")
        await page.wait_for_timeout(1000)

        # 回退点击打开弹窗
        await page.evaluate("""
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
              return;
            }
          }
        }
        """)
        await page.wait_for_timeout(1200)

        data = await page.evaluate("""
        () => {
          const nodes = [];
          const sels = [
            'textarea',
            'input[type="text"]',
            '[contenteditable="true"]',
            '[placeholder*="说点什么"]',
            'div,span,p'
          ];

          const pushed = new Set();
          for (const sel of sels) {
            document.querySelectorAll(sel).forEach(el => {
              const placeholder = el.getAttribute('placeholder') || '';
              const aria = el.getAttribute('aria-label') || '';
              const text = (el.innerText || '').trim();
              if (placeholder.includes('说点什么') || aria.includes('说点什么') || text.includes('说点什么')) {
                const key = el.tagName + '|' + (el.className || '') + '|' + placeholder + '|' + aria;
                if (pushed.has(key)) return;
                pushed.add(key);
                nodes.push({
                  tag: el.tagName,
                  className: el.className || '',
                  id: el.id || '',
                  placeholder,
                  aria,
                  text: text.slice(0, 80),
                  outerHTML: el.outerHTML.slice(0, 300)
                });
              }
            });
          }
          return nodes;
        }
        """)

        print(f"命中输入相关节点: {len(data)}")
        for i, item in enumerate(data, 1):
            print(f"\n[{i}] tag={item['tag']} id={item['id']} class={item['className']}")
            print(f"    placeholder={item['placeholder']} aria={item['aria']}")
            print(f"    text={item['text']}")
            print(f"    html={item['outerHTML']}")

        await context.close()

if __name__ == "__main__":
    asyncio.run(main())
