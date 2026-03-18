"""
Playwright 浏览器自动化模块
处理登录、导航和交互
"""

import logging
import asyncio
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime
from playwright.async_api import (
    async_playwright,
    Page,
    Browser,
    BrowserContext,
    expect,
)

logger = logging.getLogger(__name__)


class PlaywrightHandler:
    def __init__(
        self,
        platform: str = "xiaohongshu",
        headless: bool = False,
        timeout: int = 30000,
    ):
        """
        初始化 Playwright 处理器
        
        Args:
            platform: 平台名称 (xiaohongshu, douyin, kuaishou)
            headless: 是否无头模式
            timeout: 操作超时时间（毫秒）
        """
        self.platform = platform
        self.headless = headless
        self.timeout = timeout
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.playwright = None

    async def initialize(self):
        """初始化浏览器"""
        try:
            self.playwright = await async_playwright().start()
            logger.info(f"✓ Playwright 已启动")

            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                # 某些网站可能需要禁用 headless 模式的检测
                args=["--disable-blink-features=AutomationControlled"],
            )

            self.context = await self.browser.new_context(
                # 模拟真实浏览器
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                viewport={"width": 1920, "height": 1080},
            )

            self.page = await self.context.new_page()
            self.page.set_default_timeout(self.timeout)

            logger.info(f"✓ 浏览器已初始化 (平台: {self.platform}, 无头模式: {self.headless})")

        except Exception as e:
            logger.error(f"✗ 初始化失败: {e}")
            raise

    async def close(self):
        """关闭浏览器"""
        try:
            if self.page:
                await self.page.close()
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            logger.info("✓ 浏览器已关闭")
        except Exception as e:
            logger.error(f"关闭浏览器失败: {e}")

    async def login_with_qrcode(self, timeout_seconds: int = 60) -> bool:
        """
        使用二维码登录
        
        Args:
            timeout_seconds: 扫码超时时间
            
        Returns:
            登录是否成功
        """
        try:
            if self.platform == "xiaohongshu":
                await self._login_xiaohongshu_qrcode(timeout_seconds)
            elif self.platform == "douyin":
                await self._login_douyin_qrcode(timeout_seconds)
            elif self.platform == "kuaishou":
                await self._login_kuaishou_qrcode(timeout_seconds)
            else:
                raise ValueError(f"不支持的平台: {self.platform}")

            logger.info("✓ 登录成功")
            return True

        except Exception as e:
            logger.error(f"✗ 登录失败: {e}")
            return False

    async def _login_xiaohongshu_qrcode(self, timeout_seconds: int = 60):
        """小红书二维码登录"""
        await self.page.goto("https://www.xiaohongshu.com", wait_until="networkidle")
        
        # 查找二维码登录按钮
        logger.info("等待用户扫描二维码...")
        await self.page.wait_for_selector(".qrcode-login", timeout=timeout_seconds * 1000)
        
        # 等待登录完成（页面URL改变）
        await self.page.wait_for_url(lambda url: "feed" in url or "explore" in url, timeout=timeout_seconds * 1000)
        logger.info("✓ 二维码登录完成")

    async def _login_douyin_qrcode(self, timeout_seconds: int = 60):
        """抖音二维码登录"""
        await self.page.goto("https://www.douyin.com", wait_until="networkidle")
        
        logger.info("等待用户扫描二维码...")
        # 等待用户完成扫码
        await asyncio.sleep(timeout_seconds)
        logger.info("✓ 二维码登录完成")

    async def _login_kuaishou_qrcode(self, timeout_seconds: int = 60):
        """快手二维码登录"""
        await self.page.goto("https://www.kuaishou.com", wait_until="networkidle")
        
        logger.info("等待用户扫描二维码...")
        await asyncio.sleep(timeout_seconds)
        logger.info("✓ 二维码登录完成")

    async def navigate_to_comments(self) -> bool:
        """导航到评论管理页面"""
        try:
            if self.platform == "xiaohongshu":
                # 小红书内容中心 - 评论
                await self.page.goto(
                    "https://www.xiaohongshu.com/notification",
                    wait_until="networkidle"
                )
            elif self.platform == "douyin":
                # 抖音创作者中心 - 评论
                await self.page.goto(
                    "https://creator.douyin.com/creator-center/comment/all",
                    wait_until="networkidle"
                )
            elif self.platform == "kuaishou":
                # 快手创作者中心
                await self.page.goto(
                    "https://cp.kuaishou.com/article/message",
                    wait_until="networkidle"
                )

            logger.info(f"✓ 已导航到评论管理页面")
            return True

        except Exception as e:
            logger.error(f"✗ 导航失败: {e}")
            return False

    async def get_comments(self, selector: str = ".interaction-item, .comment-item") -> List[Dict]:
        """
        获取当前页面的评论列表
        
        Args:
            selector: CSS 选择器
            
        Returns:
            评论列表
        """
        try:
            comments = []
            comment_elements = await self.page.query_selector_all(selector)

            logger.info(f"发现 {len(comment_elements)} 条评论")

            for element in comment_elements:
                try:
                    # 尝试提取评论信息
                    comment_text = await element.query_selector(".interaction-content, .comment-text")
                    if comment_text:
                        text = await comment_text.text_content()
                        comments.append({
                            "text": text.strip() if text else "",
                            "element": element,
                            "timestamp": datetime.now().isoformat()
                        })
                except Exception as e:
                    logger.warning(f"提取单条评论失败: {e}")

            return comments

        except Exception as e:
            logger.error(f"获取评论失败: {e}")
            return []

    async def click_reply_button(self, comment_element) -> bool:
        """
        点击评论的回复按钮
        
        Args:
            comment_element: 评论元素
            
        Returns:
            是否成功
        """
        try:
            # 查找回复按钮
            reply_button = await comment_element.query_selector(".reply-button")
            if reply_button:
                await reply_button.click()
                logger.debug("✓ 已点击回复按钮")
                await asyncio.sleep(0.5)  # 等待输入框出现
                return True

            logger.warning("未找到回复按钮")
            return False

        except Exception as e:
            logger.error(f"点击回复按钮失败: {e}")
            return False

    async def fill_reply_text(self, text: str, input_selector: str = "p#content-textarea.content-input, p#content-textarea, .content-input[contenteditable='true'], [contenteditable='true'].content-input, textarea.comment-input, .comment-input, .reply-input") -> bool:
        """
        填入回复文本
        
        Args:
            text: 要填入的文本
            input_selector: 输入框选择器
            
        Returns:
            是否成功
        """
        try:
            await self.page.fill(input_selector, text)
            logger.debug(f"✓ 已填入回复: {text}")
            return True

        except Exception as e:
            logger.error(f"填入回复失败: {e}")
            return False

    async def submit_reply(self, button_selector: str = "button.submit, .submit-button") -> bool:
        """
        提交回复
        
        Args:
            button_selector: 发送按钮选择器
            
        Returns:
            是否成功
        """
        try:
            await self.page.click(button_selector)
            logger.info(f"✓ 已发送回复")

            # 等待提交完成
            await asyncio.sleep(1)
            return True

        except Exception as e:
            logger.error(f"提交回复失败: {e}")
            return False

    async def refresh_page(self) -> bool:
        """刷新页面"""
        try:
            await self.page.reload(wait_until="networkidle")
            logger.debug("✓ 页面已刷新")
            return True
        except Exception as e:
            logger.error(f"刷新页面失败: {e}")
            return False

    async def take_screenshot(self, filename: str = None) -> Optional[str]:
        """
        截图用于调试
        
        Args:
            filename: 保存文件名
            
        Returns:
            文件路径
        """
        try:
            if filename is None:
                filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

            path = Path("screenshots") / filename
            path.parent.mkdir(parents=True, exist_ok=True)

            await self.page.screenshot(path=str(path))
            logger.debug(f"✓ 截图已保存: {path}")
            return str(path)

        except Exception as e:
            logger.error(f"截图失败: {e}")
            return None


# 异步主函数示例
async def main():
    logging.basicConfig(level=logging.DEBUG)

    handler = PlaywrightHandler(platform="xiaohongshu", headless=False)

    try:
        await handler.initialize()
        
        # 登录
        await handler.login_with_qrcode(timeout_seconds=60)
        
        # 导航到评论页面
        await handler.navigate_to_comments()
        
        # 获取评论
        comments = await handler.get_comments()
        print(f"\n获取的评论: {comments}")
        
    finally:
        await handler.close()


if __name__ == "__main__":
    asyncio.run(main())
