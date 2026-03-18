"""
社交媒体自动回复系统 - 生产版脚本
基于 Playwright (persistent_context) + 本地 Ollama (Qwen2.5-7B)

核心特性：
1. 使用 persistent_context 保存登录状态（Cookie）
2. 本地 Ollama API 调用用于意图识别和回复生成
3. 随机延迟防止被识别为机器人
4. 完善的异常处理和日志记录
5. 清晰的 CSS 选择器占位符便于定制
"""

import asyncio
import logging
import random
import json
import re
import argparse
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Tuple
import requests
from playwright.async_api import async_playwright, Page, BrowserContext


# ==================== 日志配置 ====================
def setup_logging(log_file: str = "auto_responder.log") -> logging.Logger:
    """配置日志系统"""
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("AutoResponder")
    logger.setLevel(logging.DEBUG)

    # 文件处理器
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # 日志格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - [%(levelname)s] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logging()


# ==================== Ollama AI 客户端 ====================
class OllamaAIClient:
    """本地 Ollama AI 客户端"""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen3:8b"):
        """
        初始化 Ollama 客户端

        Args:
            base_url: Ollama 服务地址 (默认本地 11434 端口)
            model: 使用的模型名称 (推荐: qwen:7b, qwen:14b, qwen2.5, llama2)
        """
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_endpoint = f"{self.base_url}/api/generate"
        self.timeout = 30

    def check_ollama_health(self) -> bool:
        """检查 Ollama 服务是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json()
                available_models = [m['name'] for m in models.get('models', [])]
                logger.info(f"✓ Ollama 服务正常。可用模型: {available_models}")
                
                # 检查指定模型是否存在
                if not any(self.model in m for m in available_models):
                    logger.warning(f"⚠ 模型 {self.model} 未在本地，首次使用会自动下载")
                
                return True
        except requests.exceptions.ConnectionError:
            logger.error(f"✗ Ollama 服务无法连接 ({self.base_url})")
            logger.error("  请运行: ollama serve")
        except Exception as e:
            logger.error(f"✗ Ollama 健康检查失败: {e}")
        return False

    def get_ai_response(
        self,
        comment_text: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3
    ) -> Optional[str]:
        """
        调用本地 Ollama API 获取 AI 回复

        Args:
            comment_text: 评论文本
            system_prompt: 系统提示词 (为 None 则使用默认)
            temperature: 温度参数 (0.0-1.0，越低越稳定)

        Returns:
            AI 生成的回复或 None
        """
        if not system_prompt:
            system_prompt = """你是一个社交媒体运营助手。根据用户评论，你需要：
1. 识别评论的意图：
   - 价格咨询：包含"多少钱、价格、费用、支付、成本"等词
   - 产品咨询：包含"怎么样、好不好、靠谱吗"等词
   - 纯粹夸奖：包含"很好、太棒、爱死了、完美"等正面词
   - 问题反馈：包含"问题、不行、有点"等中性问题词

2. 根据意图生成合适的回复：
   - 价格咨询 → "已私信，请查收～"
   - 产品咨询 → 生成温暖、有信心的回复
   - 纯粹夸奖 → 生成真诚感谢的回复
   - 问题反馈 → 生成认真、解决问题的回复

3. 回复原则：
   - 简洁明快（不超过30字）
   - 像真人一样温暖亲切
   - 适当使用表情符号
   - 避免机械感

请直接生成回复内容，不要带任何前缀或解释。"""

        full_prompt = f"""{system_prompt}

用户评论：{comment_text}

请生成回复："""

        try:
            logger.debug(f"调用 Ollama API - 模型: {self.model}, 评论: {comment_text[:50]}...")

            response = requests.post(
                self.api_endpoint,
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "temperature": temperature,
                },
                timeout=self.timeout
            )

            if response.status_code == 200:
                result = response.json()
                ai_response = result.get("response", "").strip()
                
                if ai_response:
                    logger.debug(f"AI 回复: {ai_response}")
                    return ai_response
                else:
                    logger.warning("Ollama 返回空响应")
                    return None
            else:
                logger.error(f"Ollama API 错误 [{response.status_code}]: {response.text}")
                return None

        except requests.exceptions.Timeout:
            logger.error(f"Ollama 请求超时 ({self.timeout}s)")
            return None
        except requests.exceptions.ConnectionError:
            logger.error("无法连接到 Ollama 服务，请检查是否运行了 'ollama serve'")
            return None
        except Exception as e:
            logger.error(f"调用 Ollama API 异常: {e}")
            return None

    def identify_intent(self, comment_text: str) -> Tuple[str, Optional[str]]:
        """
        识别评论意图并获取相应回复

        Args:
            comment_text: 评论文本

        Returns:
            (意图类型, 建议的回复)
        """
        # 简单的本地关键词匹配（作为备选方案）
        comment_lower = comment_text.lower()

        if any(word in comment_lower for word in ["多少钱", "价格", "费用", "支付", "成本", "有优惠吗", "打折吗"]):
            return "price_inquiry", "已私信，请查收～"

        if any(word in comment_lower for word in ["问题", "不行", "有点", "咋样", "靠谱吗", "怎么样"]):
            return "product_inquiry", None  # 需要 AI 生成

        if any(word in comment_lower for word in ["很好", "太棒", "爱死", "完美", "不错", "赞", "👍", "❤️"]):
            return "praise", "感谢亲的支持！😊"

        # 其他情况使用 AI
        return "other", None


# ==================== Playwright 浏览器自动化 ====================
class XiaoHongShuAutomation:
    """小红书评论自动回复自动化"""

    def __init__(
        self,
        platform_url: str = "https://www.xiaohongshu.com/notification",
        user_data_dir: Optional[str] = None,
        ai_client: Optional[OllamaAIClient] = None
    ):
        """
        初始化自动化模块

        Args:
            platform_url: 目标平台 URL (小红书评论页面)
            user_data_dir: 浏览器数据目录 (用于保存登录状态)
            ai_client: Ollama AI 客户端实例
        """
        self.platform_url = platform_url
        self.user_data_dir = user_data_dir or str(Path.home() / ".xiaohongshu_browser")
        self.ai_client = ai_client or OllamaAIClient()
        self.browser = None
        self.context = None
        self.page: Optional[Page] = None
        self.is_running = False

    def _find_local_chromium_executable(self) -> Optional[str]:
        """查找本机已安装的 Playwright Chromium 可执行文件路径"""
        try:
            local_app_data = Path.home() / "AppData" / "Local"
            browsers_root = local_app_data / "ms-playwright"
            if not browsers_root.exists():
                return None

            candidates = []
            patterns = [
                "chromium-*/chrome-win/chrome.exe",
                "chromium-*/chrome-win64/chrome.exe",
                "chromium-*/chrome.exe",
            ]
            for pattern in patterns:
                candidates.extend(list(browsers_root.glob(pattern)))

            if not candidates:
                return None

            # 取最新版本目录
            best = sorted(candidates, key=lambda p: p.as_posix())[-1]
            return str(best)
        except Exception:
            return None

    def _extract_comment_age_minutes(self, text: str) -> Optional[int]:
        """从评论区域文本中提取时间并转换为分钟数"""
        if not text:
            return None

        content = text.replace("\n", " ")
        if "刚刚" in content:
            return 0

        minute_match = re.search(r"(\d+)\s*分钟前", content)
        if minute_match:
            return int(minute_match.group(1))

        hour_match = re.search(r"(\d+)\s*小时前", content)
        if hour_match:
            return int(hour_match.group(1)) * 60

        # 超过一小时或无法精确判断的情况统一按非近期处理
        if "天前" in content or "昨天" in content:
            return 24 * 60

        return None

    async def initialize(self):
        """初始化浏览器 (persistent_context 模式)"""
        try:
            logger.info("初始化浏览器...")

            # 创建持久化上下文目录
            user_data_path = Path(self.user_data_dir)
            user_data_path.mkdir(parents=True, exist_ok=True)

            self.playwright = await async_playwright().start()

            launch_kwargs = {
                "user_data_dir": self.user_data_dir,
                "headless": False,
                "args": [
                    "--disable-blink-features=AutomationControlled",  # 隐藏自动化标记
                    "--no-first-run",
                    "--no-default-browser-check"
                ]
            }

            chromium_exe = self._find_local_chromium_executable()
            if chromium_exe:
                launch_kwargs["executable_path"] = chromium_exe
                logger.info(f"使用本机 Chromium: {chromium_exe}")

            # 使用 launch_persistent_context 保存登录状态
            self.context = await self.playwright.chromium.launch_persistent_context(**launch_kwargs)

            self.page = await self.context.new_page()
            self.page.set_default_timeout(30000)

            logger.info(f"✓ 浏览器已初始化 (数据目录: {self.user_data_dir})")

        except Exception as e:
            logger.error(f"✗ 浏览器初始化失败: {e}")
            raise

    async def close(self):
        """关闭浏览器"""
        try:
            if self.page:
                await self.page.close()
            if self.context:
                await self.context.close()
            if self.playwright:
                await self.playwright.stop()
            logger.info("✓ 浏览器已关闭")
        except Exception as e:
            logger.error(f"关闭浏览器失败: {e}")

    async def navigate_to_comments_page(self) -> bool:
        """导航到评论页面"""
        try:
            logger.info(f"导航到: {self.platform_url}")
            await self.page.goto(self.platform_url, wait_until="networkidle", timeout=30000)
            logger.info("✓ 页面加载成功")
            return True

        except Exception as e:
            logger.error(f"✗ 页面加载失败: {e}")
            return False

    async def open_notification_popup(self) -> bool:
        """在通知页点击右侧缩略图，打开评论弹窗"""
        try:
            thumbnail_selectors = [
                ".interaction-item img",
                ".interaction-item picture img",
                ".interaction-item [class*='cover'] img",
                ".interaction-item [class*='image'] img",
            ]

            for selector in thumbnail_selectors:
                thumb = await self.page.query_selector(selector)
                if not thumb:
                    continue

                try:
                    await thumb.scroll_into_view_if_needed()
                    await asyncio.sleep(0.2)
                    await thumb.click()

                    # 弹窗打开后，通常会出现评论输入框
                    await self.page.wait_for_selector("textarea.comment-input, .comment-input", timeout=5000)
                    logger.info("✓ 已点击缩略图并进入评论弹窗")
                    return True
                except Exception:
                    continue

            # Fallback：按布局特征点击右侧可交互图片区（适配动态 class）
            try:
                clicked = await self.page.evaluate("""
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

                if clicked:
                    await self.page.wait_for_selector("textarea.comment-input, .comment-input", timeout=5000)
                    logger.info("✓ 已通过右侧图片区回退策略进入评论弹窗")
                    return True
            except Exception:
                pass

            logger.warning("未找到可点击的右侧缩略图，继续在当前页尝试抓取")
            return False

        except Exception as e:
            logger.warning(f"打开通知弹窗失败: {e}")
            return False

    async def get_unreplied_comments(self, recent_hours: int = 1, max_replies: int = 0) -> List[Dict]:
        """
        获取所有未回复的评论

        返回结果包含:
        - comment_text: 评论文本
        - element: 评论的 DOM 元素
        - username: 评论者用户名 (可选)
        - timestamp: 评论时间 (可选)

        占位符 CSS 选择器 (请根据实际网页源码替换):
        """
        try:
            comments_list = []
            seen_comment_keys = set()

            # 根据你的页面流程：先点击右侧图片进入弹窗，再读取评论
            await self.open_notification_popup()

            # ===== CSS 选择器占位符 =====
            # TODO: 检查实际网页，替换以下选择器
            # 评论容器选择器 (修改为实际的评论列表容器)
            comments_container_selector = ".interaction-list, .interaction-container, .comment-list"  # 小红书通知页优先
            
            # 单个评论选择器（后续会通过“作者”标记过滤已回复）
            unreplied_comment_selector = ".interaction-item, .comment-item"  # 通知页结构 + 旧版回退
            
            # 评论文本选择器
            comment_text_selector = ".interaction-content, .comment-text, .content"  # 你提供的结构优先
            
            # 评论者用户名选择器 (可选)
            username_selector = ".comment-author"  # 或 ".user-name" 或其他

            # ===== 选择器检查 =====
            container_exists = await self.page.query_selector(comments_container_selector)
            if not container_exists:
                logger.warning(f"未找到评论容器 '{comments_container_selector}'")
                logger.warning("这是一个占位符选择器，请根据实际网页源码修改")

            # 获取所有未回复的评论元素
            comment_elements = await self.page.query_selector_all(unreplied_comment_selector)
            logger.info(f"候选评论元素: {len(comment_elements)}")

            # Fallback：若结构不匹配，直接按评论文本元素回推评论块
            if not comment_elements:
                text_elements = await self.page.query_selector_all(comment_text_selector)
                logger.info(f"文本元素回退候选: {len(text_elements)}")

                for text_el in text_elements:
                    try:
                        parent_handle = await text_el.evaluate_handle(
                            "el => el.closest('.interaction-item, .comment-item, [class*=comment], li, div')"
                        )
                        parent_el = parent_handle.as_element()
                        if parent_el:
                            comment_elements.append(parent_el)
                    except Exception:
                        continue

            for idx, element in enumerate(comment_elements, 1):
                try:
                    # 已回复过滤：评论下方出现“作者”通常表示作者已回复过
                    full_text = (await element.text_content() or "").strip()
                    if "作者" in full_text:
                        logger.debug(f"  [评论 {idx}] 命中“作者”标记，判定已回复，跳过")
                        continue

                    # 仅处理最近一小时评论
                    age_minutes = self._extract_comment_age_minutes(full_text)
                    if age_minutes is None:
                        logger.debug(f"  [评论 {idx}] 未识别到评论时间，按非近期处理，跳过")
                        continue
                    if age_minutes > recent_hours * 60:
                        logger.debug(f"  [评论 {idx}] 评论时间 {age_minutes} 分钟前，超过最近{recent_hours}小时阈值，跳过")
                        continue

                    # 提取评论文本
                    text_element = await element.query_selector(comment_text_selector)
                    if not text_element:
                        logger.warning(f"  [前缀 {idx}] 未找到评论文本元素")
                        continue

                    comment_text = await text_element.text_content()
                    if not comment_text:
                        continue

                    # 提取用户名 (可选)
                    username = "Unknown"
                    try:
                        username_elem = await element.query_selector(username_selector)
                        if username_elem:
                            username = await username_elem.text_content()
                    except:
                        pass

                    comments_list.append({
                        "comment_text": comment_text.strip(),
                        "element": element,
                        "username": username.strip() if username else "Unknown",
                        "age_minutes": age_minutes,
                        "timestamp": datetime.now().isoformat(),
                        "index": idx
                    })

                    dedup_key = (comment_text.strip(), age_minutes)
                    if dedup_key in seen_comment_keys:
                        comments_list.pop()
                        logger.debug(f"  [评论 {idx}] 命中重复评论，已去重")
                        continue
                    seen_comment_keys.add(dedup_key)

                    logger.debug(f"  [评论 {idx}] {username}: {comment_text[:50]}...")

                except Exception as e:
                    logger.debug(f"  [评论 {idx}] 提取失败: {e}")
                    continue

            if max_replies and max_replies > 0:
                comments_list = comments_list[:max_replies]

            return comments_list

        except Exception as e:
            logger.error(f"获取评论列表失败: {e}")
            return []

    async def reply_to_comment(
        self,
        comment_element,
        reply_text: str,
        random_delay: bool = True
    ) -> bool:
        """
        回复单条评论

        占位符 CSS 选择器 (请根据实际网页源码替换):
        """
        try:
            # 添加随机延迟（防止被识别为机器人）
            if random_delay:
                delay = random.uniform(2, 5)  # 2-5 秒随机延迟
                logger.info(f"等待 {delay:.2f}s 再操作...")
                await asyncio.sleep(delay)

            # ===== CSS 选择器占位符 - 回复按钮 =====
            # TODO: 根据实际网页修改
            reply_button_selector = "button:has(svg.reply-icon), .reply-btn, .reply-button, .reply-icon, svg.reply-icon"  # 兼容弹窗中的 reply-icon
            
            # 回复输入框选择器
            reply_input_selector = "p#content-textarea.content-input, p#content-textarea, .content-input[contenteditable='true'], [contenteditable='true'].content-input, textarea.comment-input, .comment-input, .reply-input"  # 弹窗真实输入框优先
            
            # 发送按钮选择器（优先使用你提供的精确路径）
            send_button_selector = "#noteContainer > div.interaction-container > div.interactions.engage-bar > div > div > div.bottom > div > div.right-btn-area > button.btn.submit.gray, #noteContainer > div.interaction-container > div.interactions.engage-bar > div > div > div.bottom > div > div.right-btn-area > button.btn.submit, button.submit, .send-btn, .reply-submit, .submit-button, button:has-text('发送')"

            # ===== 操作流程 =====
            logger.debug(f"定位回复按钮: {reply_button_selector}")
            reply_button = await comment_element.query_selector(reply_button_selector)

            if not reply_button:
                logger.warning(f"未找到回复按钮，尝试直接定位输入框")
                # 备选：直接滚动到评论后定位
                await comment_element.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)

            else:
                # 点击回复按钮打开输入框
                logger.debug("点击回复按钮...")
                await reply_button.click()
                await asyncio.sleep(1)  # 等待输入框出现

            # 定位输入框
            logger.debug(f"定位输入框: {reply_input_selector}")
            reply_input = await self.page.query_selector(reply_input_selector)

            if not reply_input:
                logger.error(f"未找到输入框 '{reply_input_selector}'")
                logger.error("这是一个占位符选择器，请检查实际网页源码")
                return False

            # 填入回复内容
            logger.debug(f"填入回复内容: {reply_text}")
            await reply_input.click()
            await reply_input.fill(reply_text)
            await reply_input.dispatch_event("input")
            await reply_input.dispatch_event("change")
            await asyncio.sleep(0.5)

            # 点击发送按钮
            logger.debug(f"定位发送按钮: {send_button_selector}")
            try:
                await self.page.wait_for_selector(send_button_selector, state="visible", timeout=3000)
            except Exception:
                pass

            send_button = await self.page.query_selector(send_button_selector)

            if not send_button:
                logger.warning(f"未找到发送按钮 '{send_button_selector}'，尝试按 Enter 发送")
                await reply_input.press("Enter")
                await asyncio.sleep(1)
                logger.info("✓ 已通过 Enter 提交回复")
                return True

            logger.debug("点击发送按钮...")
            await send_button.click()

            # 成功提示检测：发送后页面会出现“评论成功”
            try:
                await self.page.wait_for_selector("text=评论成功", timeout=2500)
                logger.info("✓ 检测到“评论成功”提示")
            except Exception:
                logger.debug("未捕获到“评论成功”提示，继续按已点击发送处理")

            # 等待发送完成
            await asyncio.sleep(2)

            logger.info(f"✓ 评论回复成功: {reply_text[:50]}...")
            return True

        except Exception as e:
            logger.error(f"✗ 回复评论失败: {e}")
            return False

    async def monitoring_loop(self, check_interval: int = 300, recent_hours: int = 1, max_replies: int = 0):
        """
        主监控循环

        Args:
            check_interval: 检查间隔 (秒，默认 300 = 5 分钟)
        """
        self.is_running = True
        iteration = 0

        logger.info("=" * 70)
        logger.info(f"开始监控评论 (每 {check_interval}s = {check_interval/60:.1f} 分钟检查一次)")
        logger.info("=" * 70)

        try:
            while self.is_running:
                iteration += 1
                check_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                logger.info(f"\n【第 {iteration} 次检查】- {check_time}")

                try:
                    # 1. 导航到评论页面
                    if not await self.navigate_to_comments_page():
                        logger.warning("页面加载失败，跳过本次循环")
                        await asyncio.sleep(check_interval)
                        continue

                    # 2. 获取未回复的评论
                    comments = await self.get_unreplied_comments(
                        recent_hours=recent_hours,
                        max_replies=max_replies
                    )

                    if not comments:
                        logger.info("暂无未回复的评论")
                        await asyncio.sleep(check_interval)
                        continue

                    # 3. 处理每条评论
                    for idx, comment in enumerate(comments, 1):
                        logger.info(f"\n处理评论 [{idx}/{len(comments)}]")
                        logger.info(f"  用户: {comment['username']}")
                        logger.info(f"  时间: {comment.get('age_minutes', '未知')} 分钟前")
                        logger.info(f"  内容: {comment['comment_text'][:60]}...")

                        # 识别意图
                        intent, template_reply = self.ai_client.identify_intent(comment['comment_text'])
                        logger.debug(f"  意图识别: {intent}")

                        # 生成回复（强制先等待 Ollama 返回）
                        logger.info("  正在等待 Ollama 生成回复...")
                        reply = self.ai_client.get_ai_response(comment['comment_text'])
                        if not reply:
                            if template_reply:
                                logger.warning("  Ollama 未返回内容，回退模板回复")
                                reply = template_reply
                            else:
                                logger.warning("  Ollama 未返回内容，使用默认回复")
                                reply = "感谢评论！"

                        logger.info(f"  生成回复: {reply}")

                        # 发送回复
                        success = await self.reply_to_comment(
                            comment['element'],
                            reply,
                            random_delay=True
                        )

                        if not success:
                            logger.warning(f"  ✗ 回复发送失败")

                    logger.info(f"\n等待 {check_interval}s 进行下一次检查...")
                    await asyncio.sleep(check_interval)

                except Exception as e:
                    logger.error(f"检查循环出错: {e}")
                    logger.error("跳过本次循环，继续监控...")
                    await asyncio.sleep(check_interval)

        except KeyboardInterrupt:
            logger.info("\n用户中断")
        finally:
            self.is_running = False


# ==================== CSS 选择器调试工具 ====================
class SelectorDebugger:
    """用于调试 CSS 选择器的工具"""

    @staticmethod
    async def inspect_page_structure(page: Page, output_file: str = "page_structure.html"):
        """
        获取页面 DOM 结构用于调试

        Args:
            page: Playwright Page 对象
            output_file: 输出文件名
        """
        try:
            content = await page.content()
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"✓ 页面源码已保存: {output_file}")
        except Exception as e:
            logger.error(f"保存页面源码失败: {e}")

    @staticmethod
    async def test_selector(page: Page, selector: str) -> bool:
        """测试选择器是否有效"""
        try:
            element = await page.query_selector(selector)
            if element:
                logger.info(f"✓ 选择器有效: {selector}")
                return True
            else:
                logger.warning(f"✗ 选择器无效或未找到元素: {selector}")
                return False
        except Exception as e:
            logger.error(f"测试选择器失败: {e}")
            return False

    @staticmethod
    async def get_element_info(page: Page, selector: str) -> Optional[Dict]:
        """获取元素信息"""
        try:
            element = await page.query_selector(selector)
            if element:
                text = await element.text_content()
                outer_html = await element.evaluate("el => el.outerHTML")
                return {
                    "text": text,
                    "html": outer_html[:200]  # 前 200 字
                }
        except Exception as e:
            logger.error(f"获取元素信息失败: {e}")
        return None


# ==================== 主程序 ====================
def _safe_int_input(prompt: str, default: int, min_value: int = 0) -> int:
    """读取整数输入，空输入使用默认值，非法输入回退默认值"""
    raw = input(f"{prompt} [{default}]: ").strip()
    if raw == "":
        return default
    try:
        value = int(raw)
        if value < min_value:
            logger.warning(f"输入值小于最小值 {min_value}，已使用默认值 {default}")
            return default
        return value
    except ValueError:
        logger.warning(f"输入不是整数，已使用默认值 {default}")
        return default


def interactive_args() -> argparse.Namespace:
    """交互式输入运行参数（适合双击 EXE）"""
    print("\n" + "=" * 70)
    print("社交媒体自动回复系统 - 交互启动")
    print("直接回车可使用默认值")
    print("=" * 70)

    interval_minutes = _safe_int_input("每隔多少分钟检查一次", 5, min_value=1)
    recent_hours = _safe_int_input("仅处理最近几小时评论", 1, min_value=1)
    max_replies = _safe_int_input("每轮最多回复几条（0=不限制）", 0, min_value=0)

    once_raw = input("仅运行一轮后退出？(y/N) [N]: ").strip().lower()
    once = once_raw in {"y", "yes", "1", "是"}

    debug_raw = input("是否进入调试模式？(y/N) [N]: ").strip().lower()
    debug = debug_raw in {"y", "yes", "1", "是"}

    print("=" * 70 + "\n")

    return argparse.Namespace(
        interval_minutes=interval_minutes,
        recent_hours=recent_hours,
        max_replies=max_replies,
        once=once,
        debug=debug,
        interactive=True,
    )


def parse_args():
    parser = argparse.ArgumentParser(description="社交媒体自动回复系统")
    parser.add_argument("--interval-minutes", type=int, default=5, help="每隔多少分钟检查一次")
    parser.add_argument("--recent-hours", type=int, default=1, help="仅处理最近几小时的评论")
    parser.add_argument("--max-replies", type=int, default=0, help="每轮最多回复N条，0表示不限制")
    parser.add_argument("--once", action="store_true", help="只运行一轮检查后退出")
    parser.add_argument("--debug", action="store_true", help="调试模式")
    parser.add_argument("--interactive", action="store_true", help="交互式输入运行参数")

    args = parser.parse_args()

    auto_interactive = bool(getattr(sys, "frozen", False)) and len(sys.argv) == 1
    if args.interactive or auto_interactive:
        return interactive_args()

    return args


async def main(args=None):
    """主程序入口"""

    if args is None:
        args = parse_args()

    if args.debug:
        await debug_mode()
        return

    logger.info("=" * 70)
    logger.info("社交媒体自动回复系统 v1.0")
    logger.info("基于 Playwright + 本地 Ollama AI")
    logger.info(f"运行参数: 间隔={args.interval_minutes}分钟, 最近={args.recent_hours}小时, 每轮最多={args.max_replies or '不限制'}条")
    logger.info("=" * 70)

    # 初始化 AI 客户端
    logger.info("\n[1/3] 初始化 Ollama AI 客户端...")
    ai_client = OllamaAIClient(
        base_url="http://localhost:11434",
        model="qwen3:8b"
    )

    if not ai_client.check_ollama_health():
        logger.error("✗ Ollama 服务不可用，系统退出")
        logger.error("请运行: ollama serve")
        return

    # 初始化自动化模块
    logger.info("\n[2/3] 初始化浏览器自动化...")
    automation = XiaoHongShuAutomation(
        platform_url="https://www.xiaohongshu.com/notification",
        user_data_dir=str(Path.home() / ".xiaohongshu_auto_responder"),
        ai_client=ai_client
    )

    try:
        await automation.initialize()

        logger.info("\n[3/3] 启动监控循环...")
        logger.info("首次运行，请手动扫码登录。之后脚本会自动记录登录状态。")

        # 启动监控循环
        if args.once:
            logger.info("单轮模式：仅执行一次抓取流程")
            if await automation.navigate_to_comments_page():
                comments = await automation.get_unreplied_comments(
                    recent_hours=args.recent_hours,
                    max_replies=args.max_replies
                )
                logger.info(f"单轮模式命中候选评论: {len(comments)}")
        else:
            await automation.monitoring_loop(
                check_interval=max(60, args.interval_minutes * 60),
                recent_hours=max(1, args.recent_hours),
                max_replies=max(0, args.max_replies)
            )

    except KeyboardInterrupt:
        logger.info("\n正在安全关闭...")
    except Exception as e:
        logger.error(f"系统异常: {e}")
    finally:
        await automation.close()


# ==================== 调试模式入口 ====================
async def debug_mode():
    """调试模式入口"""
    logger.info("进入调试模式...")

    ai_client = OllamaAIClient()
    automation = XiaoHongShuAutomation(ai_client=ai_client)

    try:
        await automation.initialize()

        # 测试 AI
        logger.info("\n--- 测试 AI 功能 ---")
        test_comments = [
            "这个产品多少钱？",
            "天哪，太棒了！爱死了！",
            "有问题，能退货吗？"
        ]

        for comment in test_comments:
            logger.info(f"\n评论: {comment}")
            intent, reply = ai_client.identify_intent(comment)
            logger.info(f"意图: {intent}")
            if reply:
                logger.info(f"快速回复: {reply}")
            else:
                ai_reply = ai_client.get_ai_response(comment)
                logger.info(f"AI 生成: {ai_reply}")

    finally:
        await automation.close()


if __name__ == "__main__":
    cli_args = parse_args()
    asyncio.run(main(cli_args))
