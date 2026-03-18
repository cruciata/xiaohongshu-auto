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
        print(f"[INFO] 最近一小时未回复候选: {len(comments)}")
        if not comments:
            print("[DONE] 无需回复的近期评论")
            return

        target = comments[0]
        comment_text = target["comment_text"]
        print(f"[INFO] 目标评论: {comment_text}")

        intent, template = ai.identify_intent(comment_text)
        print(f"[INFO] 意图: {intent}")

        print("[INFO] 等待 Ollama 返回回复...")
        reply = ai.get_ai_response(comment_text)
        if not reply:
            reply = template or "感谢评论！"
            print("[WARN] Ollama 无回复，使用回退回复")

        print(f"[INFO] 发送内容: {reply}")
        success = await automation.reply_to_comment(target["element"], reply, random_delay=False)
        print(f"[RESULT] 发送结果: {success}")

    finally:
        await automation.close()


if __name__ == "__main__":
    asyncio.run(main())
