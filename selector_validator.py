"""
选择器验证工具
用于快速测试和验证 CSS 选择器是否正确
"""

import asyncio
import logging
import json
from pathlib import Path
from typing import Dict, List
from auto_responder_production import SelectorDebugger, OllamaAIClient

logger = logging.getLogger(__name__)


class SelectorValidator:
    """选择器验证工具"""

    def __init__(self):
        self.results = {}

    async def validate_selectors(self, page, selectors: Dict[str, str]) -> Dict:
        """
        验证一组选择器

        Args:
            page: Playwright Page 对象
            selectors: 选择器字典 {"名称": "选择器"}

        Returns:
            验证结果
        """
        results = {}

        for name, selector in selectors.items():
            try:
                element = await page.query_selector(selector)
                if element:
                    text = await element.text_content() if selector not in [
                        "button", "input"
                    ] else None
                    results[name] = {
                        "status": "✓",
                        "selector": selector,
                        "found": True,
                        "text_preview": str(text)[:100] if text else ""
                    }
                    logger.info(f"✓ {name}: 找到元素")
                else:
                    results[name] = {
                        "status": "✗",
                        "selector": selector,
                        "found": False,
                        "text_preview": ""
                    }
                    logger.warning(f"✗ {name}: 未找到元素")

            except Exception as e:
                results[name] = {
                    "status": "✗",
                    "selector": selector,
                    "found": False,
                    "error": str(e),
                    "text_preview": ""
                }
                logger.error(f"✗ {name}: 验证失败 - {e}")

        return results

    def print_results(self, results: Dict):
        """打印验证结果"""
        print("\n" + "=" * 60)
        print("选择器验证结果")
        print("=" * 60)

        for name, result in results.items():
            status = result["status"]
            if result["found"]:
                print(f"\n{status} {name}")
                print(f"   选择器: {result['selector']}")
                if result["text_preview"]:
                    print(f"   内容: {result['text_preview'][:100]}")
            else:
                print(f"\n{status} {name}")
                print(f"   选择器: {result['selector']}")
                if "error" in result:
                    print(f"   错误: {result['error']}")

        print("\n" + "=" * 60)

    def save_results(self, results: Dict, filename: str = "selector_validation.json"):
        """保存验证结果"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        logger.info(f"✓ 结果已保存: {filename}")


# 小红书选择器定义
XIAOHONGSHU_SELECTORS = {
    "页面标题": "h1",
    "评论列表容器": ".comment-list, .feed-list, [class*='comment']",
    "单条评论": ".feed-item, .comment-item, [class*='item']",
    "评论文本": ".comment-text, .content, [class*='text']",
    "用户名": ".author, .user-name, [class*='author']",
    "回复按钮": ".reply-btn, [class*='reply']:not(textarea)",
    "输入框": "textarea, .reply-input, [class*='input']",
    "发送按钮": ".send-btn, button[type='submit'], [class*='send']"
}

# 抖音选择器定义
DOUYIN_SELECTORS = {
    "页面标题": "h1",
    "评论列表容器": ".comment-section, [class*='comment']",
    "单条评论": ".comment-item, .msg, [class*='item']",
    "评论文本": ".comment-text, .content, [class*='text']",
    "用户名": ".user-name, .author, [class*='user']",
    "回复按钮": ".reply-button, [class*='reply']",
    "输入框": "textarea, input[type='text']",
    "发送按钮": ".btn, button[type='submit']"
}

# 快手选择器定义
KUAISHOU_SELECTORS = {
    "页面标题": "h1",
    "评论列表容器": ".comment-list, [class*='list']",
    "单条评论": ".comment-item, .message-item",
    "评论文本": ".comment-text, .content",
    "用户名": ".user-name, .author",
    "回复按钮": ".reply-btn, [aria-label*='reply']",
    "输入框": "textarea, input",
    "发送按钮": ".send-btn, button[type='submit']"
}


async def interactive_selector_finder():
    """交互式选择器查找工具"""

    from playwright.async_api import async_playwright

    print("\n" + "=" * 60)
    print("选择器查找工具 (交互模式)")
    print("=" * 60)

    url = input("\n请输入目标 URL: ").strip()
    if not url.startswith("http"):
        url = "https://" + url

    platform = input("选择平台 (xiaohongshu/douyin/kuaishou): ").strip().lower()

    if platform == "xiaohongshu":
        selectors = XIAOHONGSHU_SELECTORS
    elif platform == "douyin":
        selectors = DOUYIN_SELECTORS
    elif platform == "kuaishou":
        selectors = KUAISHOU_SELECTORS
    else:
        selectors = XIAOHONGSHU_SELECTORS

    print(f"\n正在打开浏览器... (前往: {url})")
    print("请手动登录，然后在脚本中输入 'ready' 继续")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        # 等待用户准备好
        while True:
            user_input = input("\n请在浏览器中登录，完成后输入 'ready': ").strip().lower()
            if user_input == "ready":
                break

        print("\n正在验证选择器...")
        validator = SelectorValidator()
        results = await validator.validate_selectors(page, selectors)

        # 打印结果
        validator.print_results(results)

        # 保存结果
        save_choice = input("\n是否保存结果? (y/n): ").strip().lower()
        if save_choice == 'y':
            filename = f"validation_{platform}.json"
            validator.save_results(results, filename)

        # 交互式调试
        while True:
            custom_selector = input("\n输入自定义选择器进行测试 (或 'exit' 退出): ").strip()
            if custom_selector.lower() == "exit":
                break

            try:
                element = await page.query_selector(custom_selector)
                if element:
                    text = await element.text_content()
                    print(f"✓ 找到元素: {str(text)[:100]}")
                else:
                    print(f"✗ 未找到元素")
            except Exception as e:
                print(f"✗ 错误: {e}")

        await browser.close()

    print("\n感谢使用！")


async def batch_validate():
    """批量验证多个平台的选择器"""

    from playwright.async_api import async_playwright

    platforms = {
        "xiaohongshu": {
            "url": "https://www.xiaohongshu.com/notification",
            "selectors": XIAOHONGSHU_SELECTORS
        },
        "douyin": {
            "url": "https://creator.douyin.com/creator-center/comment/all",
            "selectors": DOUYIN_SELECTORS
        },
        "kuaishou": {
            "url": "https://cp.kuaishou.com/article/message",
            "selectors": KUAISHOU_SELECTORS
        }
    }

    validator = SelectorValidator()

    print("\n" + "=" * 60)
    print("批量选择器验证")
    print("=" * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)

        for platform_name, config in platforms.items():
            print(f"\n【{platform_name}】")
            print(f"URL: {config['url']}")

            try:
                page = await browser.new_page()
                await page.goto(config['url'], wait_until="networkidle", timeout=15000)

                results = await validator.validate_selectors(page, config['selectors'])
                validator.print_results(results)

                # 保存结果
                validator.save_results(results, f"validation_{platform_name}.json")

                await page.close()

            except Exception as e:
                logger.error(f"验证 {platform_name} 失败: {e}")

        await browser.close()

    print("\n批量验证完成！")


async def test_ai_with_comments():
    """测试 AI 功能与评论样本"""

    logger.info("测试 Ollama AI 功能...")

    ai_client = OllamaAIClient()

    if not ai_client.check_ollama_health():
        logger.error("Ollama 服务不可用")
        return

    # 测试评论
    test_comments = [
        "这个产品多少钱？",
        "天哪，太棒了！超级爱！❤️",
        "产品质量有问题，能退货吗？",
        "怎么才能参加你的课程呢？",
        "点赞👍👍👍"
    ]

    print("\n" + "=" * 60)
    print("AI 意图识别与回复生成测试")
    print("=" * 60)

    for comment in test_comments:
        print(f"\n【评论】{comment}")

        # 识别意图
        intent, template_reply = ai_client.identify_intent(comment)
        print(f"意图: {intent}")

        if template_reply:
            print(f"模板回复: {template_reply}")
        else:
            # 生成 AI 回复
            ai_reply = ai_client.get_ai_response(comment)
            print(f"AI 生成: {ai_reply if ai_reply else '(失败)'}")

    print("\n" + "=" * 60)


async def main():
    """主函数"""

    print("\n" + "=" * 60)
    print("社交媒体自动回复系统 - 验证工具")
    print("=" * 60)

    menu = """
选择操作:
1. 交互式选择器查找 (推荐首次使用)
2. 批量验证所有平台
3. 测试 AI 功能
4. 退出

请输入 (1-4): """

    while True:
        choice = input(menu).strip()

        if choice == "1":
            await interactive_selector_finder()
        elif choice == "2":
            await batch_validate()
        elif choice == "3":
            await test_ai_with_comments()
        elif choice == "4":
            print("再见！")
            break
        else:
            print("无效选择，请重试")


if __name__ == "__main__":
    import sys

    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - [%(levelname)s] - %(message)s'
    )

    if len(sys.argv) > 1:
        if sys.argv[1] == "interactive":
            asyncio.run(interactive_selector_finder())
        elif sys.argv[1] == "batch":
            asyncio.run(batch_validate())
        elif sys.argv[1] == "ai":
            asyncio.run(test_ai_with_comments())
    else:
        asyncio.run(main())
