"""
完整示例脚本 - 展示所有模块的使用方法

这个文件演示了如何集成:
1. Ollama AI 客户端
2. Playwright 自动化
3. 意图识别和回复生成
4. 完整工作流
"""

import asyncio
import logging
from pathlib import Path
from typing import Optional

# 如果其他模块与本脚本在同一目录，可以直接导入
# 否则需要添加路径
try:
    from ollama_client import OllamaClient
    from playwright_handler import PlaywrightHandler
    from intent_parser import IntentParser, ResponseGenerator, Comment
except ImportError:
    print("请确保在项目目录中运行此脚本")
    exit(1)

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - [%(levelname)s] - %(message)s'
)
logger = logging.getLogger(__name__)


async def example_1_basic_ollama():
    """示例 1: 基础 Ollama 调用"""
    logger.info("=" * 60)
    logger.info("示例 1: 基础 Ollama 调用")
    logger.info("=" * 60)

    # 初始化 AI 客户端
    ai = OllamaClient(
        base_url="http://localhost:11434",
        model="qwen:7b"
    )

    # 检查服务健康状态
    if not ai.check_ollama_health():
        logger.error("Ollama 服务不可用")
        return

    # 测试评论列表
    test_comments = [
        "这个产品多少钱？",
        "太好用了，爱死了！✨",
        "有问题，能退货不？"
    ]

    # 调用 AI 识别意图和生成回复
    for comment in test_comments:
        logger.info(f"\n评论: {comment}")

        # 识别意图
        intent, reason, _ = ai.identify_intent(
            comment,
            "识别评论意图: price_inquiry, praise, question, complaint, other"
        )
        logger.info(f"意图: {intent}")
        logger.info(f"原因: {reason}")

        # 生成回复
        reply = ai.generate_reply(comment, intent)
        if reply:
            logger.info(f"生成回复: {reply}")


async def example_2_playwright_navigation():
    """示例 2: Playwright 浏览器自动化"""
    logger.info("=" * 60)
    logger.info("示例 2: Playwright 浏览器导航")
    logger.info("=" * 60)

    handler = PlaywrightHandler(
        platform="xiaohongshu",
        headless=False,  # 显示浏览器
        timeout=30000
    )

    try:
        # 初始化浏览器
        await handler.initialize()

        # 导航到评论页面 (需要手动登录)
        logger.info("请在浏览器中手动登录...")
        success = await handler.navigate_to_comments()

        if success:
            # 获取评论
            comments = await handler.get_comments()
            logger.info(f"获取到 {len(comments)} 条评论")

            for comment in comments:
                logger.info(f"  - {comment['text'][:50]}...")

        else:
            logger.warning("导航失败")

    finally:
        await handler.close()


async def example_3_intent_parsing():
    """示例 3: 意图解析和回复生成"""
    logger.info("=" * 60)
    logger.info("示例 3: 意图解析")
    logger.info("=" * 60)

    # 配置规则
    rules = {
        "system_prompt": "分析评论意图",
        "responses": {
            "price_inquiry": "私信我帮你解答～",
            "praise": "谢谢亲的支持！😊",
            "question": "感谢提问，稍后给你详细回复哦~",
            "complaint": "非常抱歉，私信详聊改进方案",
            "other": "感谢评论！"
        }
    }

    # 初始化解析器
    parser = IntentParser(rules)

    # 测试注释
    test_comments = [
        "多少钱啊？",
        "超级喜欢！！！",
        "怎么用啊？"
    ]

    # 基于规则识别意图 (不使用 AI)
    for comment_text in test_comments:
        logger.info(f"\n评论: {comment_text}")

        intent, reason, _ = parser.parse_intent(
            comment_text,
            ollama_client=None,
            use_ai=False  # 使用规则匹配
        )

        template = parser.get_response_template(intent)
        logger.info(f"意图: {intent}")
        logger.info(f"回复: {template}")


async def example_4_complete_workflow():
    """示例 4: 完整工作流 (需要 Ollama 和登录)"""
    logger.info("=" * 60)
    logger.info("示例 4: 完整工作流")
    logger.info("=" * 60)

    # 初始化所有组件
    ai_client = OllamaClient()
    handler = PlaywrightHandler(headless=False)

    # 配置解析器
    rules = {
        "system_prompt": "分析评论意图",
        "responses": {
            "price_inquiry": "私信我帮你解答～",
            "praise": "谢谢亲的支持！😊",
            "question": "感谢提问，稍后给你详细回复哦~",
            "complaint": "非常抱歉，私信详聊改进方案",
            "other": "感谢评论！"
        }
    }

    parser = IntentParser(rules)
    generator = ResponseGenerator(ai_client, parser)

    try:
        # 检查 Ollama
        if not ai_client.check_ollama_health():
            logger.error("Skip Ollama check")
            return

        # 初始化浏览器
        await handler.initialize()

        # 模拟评论列表 (实际应该从页面获取)
        mock_comments = [
            Comment("这个有优惠吗？", "2024-01-15T10:00:00", "xiaohongshu"),
            Comment("爱不释手！", "2024-01-15T10:01:00", "xiaohongshu"),
            Comment("怎么发货？", "2024-01-15T10:02:00", "xiaohongshu"),
        ]

        # 处理每条评论
        for comment in mock_comments:
            logger.info(f"\n处理评论: {comment.text}")

            result = generator.process_comment(
                comment,
                use_ai_intent=False,  # 先用规则
                use_ai_reply=True,    # 再用 AI 生成
                use_template_reply=True  # 最后用模板
            )

            logger.info(f"  意图: {result['intent']}")
            logger.info(f"  回复: {result['reply']}")
            logger.info(f"  成功: {result['success']}")

    finally:
        await handler.close()


async def example_5_mock_monitoring_loop():
    """示例 5: 模拟监控循环 (不需要浏览器登录)"""
    logger.info("=" * 60)
    logger.info("示例 5: 模拟监控循环")
    logger.info("=" * 60)

    # 初始化 AI 和解析器
    ai_client = OllamaClient()
    parser = IntentParser({
        "system_prompt": "分析评论意图",
        "responses": {
            "price_inquiry": "私信我帮你解答～",
            "praise": "谢谢亲的支持！😊",
            "question": "感谢提问，稍后给你详细回复哦~",
            "complaint": "非常抱歉，私信详聊改进方案",
            "other": "感谢评论！"
        }
    })
    generator = ResponseGenerator(ai_client, parser)

    # 模拟评论数据
    mock_comment_batches = [
        [
            Comment("多少钱？", "2024-01-15T10:00:00", "xiaohongshu"),
            Comment("太棒了", "2024-01-15T10:01:00", "xiaohongshu"),
        ],
        [
            Comment("怎么用？", "2024-01-15T10:05:00", "xiaohongshu"),
        ],
        []  # 没有新评论
    ]

    # 模拟 3 次监控循环
    for iteration, comments in enumerate(mock_comment_batches, 1):
        logger.info(f"\n【第 {iteration} 次检查】")

        if not comments:
            logger.info("暂无新评论")
            continue

        logger.info(f"找到 {len(comments)} 条评论")

        for idx, comment in enumerate(comments, 1):
            logger.info(f"\n  [{idx}/{len(comments)}] {comment.text}")

            # 处理评论
            result = generator.process_comment(comment)

            if result['success']:
                logger.info(f"  ✓ 意图: {result['intent']}")
                logger.info(f"  ✓ 回复: {result['reply']}")
            else:
                logger.warning(f"  ✗ 处理失败: {result.get('error')}")


async def example_6_ai_response_customization():
    """示例 6: 自定义 AI 提示词"""
    logger.info("=" * 60)
    logger.info("示例 6: 自定义 AI 提示词")
    logger.info("=" * 60)

    ai = OllamaClient()

    if not ai.check_ollama_health():
        logger.error("Ollama 不可用")
        return

    # 自定义系统提示词 (不同的回复风格)
    custom_prompts = {
        "专业型": """你是一个专业的商品客服。
用户评论需要专业、正式的回复。
回复应该包含实际有用的信息。
避免使用过多表情符号。""",

        "温暖型": """你是一个友好、温暖的客服。
用户评论需要真诚、温暖的回复。
可以大量使用表情符号和感叹号。
让用户感到被关心。""",

        "幽默型": """你是一个幽默搞笑的客服。
用户评论需要幽默、有趣的回复。
可以使用网络梗和自嘲。
让用户开心。"""
    }

    test_comment = "这个产品真的好用吗？"

    for style, prompt in custom_prompts.items():
        logger.info(f"\n【{style}】")
        reply = ai.get_ai_response(test_comment, system_prompt=prompt)
        logger.info(f"回复: {reply}")


async def main():
    """主菜单"""
    print("\n" + "=" * 60)
    print("社交媒体自动回复系统 - 完整使用示例")
    print("=" * 60)

    menu = """
选择要运行的示例:
1. 基础 Ollama 调用 (需要 Ollama 运行)
2. Playwright 浏览器导航 (需要手动登录)
3. 意图解析 (不需要任何外部服务)
4. 完整工作流 (需要 Ollama 和登录)
5. 模拟监控循环 (推荐先试这个)
6. 自定义 AI 提示词 (需要 Ollama)
0. 退出

请选择 (0-6): """

    while True:
        try:
            choice = input(menu).strip()

            if choice == "0":
                print("再见！")
                break
            elif choice == "1":
                await example_1_basic_ollama()
            elif choice == "2":
                logger.warning("需要手动在浏览器中登录，取消此示例")
                # await example_2_playwright_navigation()
            elif choice == "3":
                await example_3_intent_parsing()
            elif choice == "4":
                logger.warning("此示例需要完整设置，推荐先运行示例 5")
                # await example_4_complete_workflow()
            elif choice == "5":
                await example_5_mock_monitoring_loop()
            elif choice == "6":
                await example_6_ai_response_customization()
            else:
                print("无效选择，请重试")

        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            logger.error(f"运行失败: {e}")


if __name__ == "__main__":
    asyncio.run(main())
