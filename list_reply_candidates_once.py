import asyncio
from pathlib import Path

from auto_responder_production import XiaoHongShuAutomation, OllamaAIClient


async def main():
    ai = OllamaAIClient(base_url="http://localhost:11434", model="qwen3:8b")
    if not ai.check_ollama_health():
        print("[FAIL] Ollama 不可用")
        return

    automation = XiaoHongShuAutomation(
        platform_url="https://www.xiaohongshu.com/notification",
        user_data_dir=str(Path.home() / ".xiaohongshu_auto_responder"),
        ai_client=ai,
    )

    try:
        await automation.initialize()

        ok = await automation.navigate_to_comments_page()
        if not ok:
            print("[FAIL] 页面导航失败")
            return

        comments = await automation.get_unreplied_comments()
        print(f"\n[INFO] 判定为“需要回复”的评论数: {len(comments)}")

        if not comments:
            print("[INFO] 当前没有命中规则的评论（最近一小时 + 非作者已回复）")
            return

        print("\n===== 需要回复的评论清单（仅展示，不发送） =====")
        for i, comment in enumerate(comments, 1):
            text = (comment.get("comment_text") or "").strip().replace("\n", " ")
            username = comment.get("username", "Unknown")
            age_minutes = comment.get("age_minutes", "未知")
            print(f"\n[{i}] 用户: {username}")
            print(f"    时间: {age_minutes} 分钟前")
            print(f"    内容: {text}")

    finally:
        await automation.close()


if __name__ == "__main__":
    asyncio.run(main())
