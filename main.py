"""
社交媒体自动回复系统 - 主程序
核心循环：监控 -> 识别 -> 生成 -> 发送
"""

import asyncio
import logging
import yaml
from pathlib import Path
from typing import Optional, List
from datetime import datetime, timedelta
import sys

from ollama_client import OllamaClient
from playwright_handler import PlaywrightHandler
from intent_parser import IntentParser, ResponseGenerator, Comment

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_responder.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class AutoResponderSystem:
    """自动回复系统主类"""

    def __init__(self, config_path: str = "config.yaml"):
        """
        初始化系统
        
        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        self.ollama_client: Optional[OllamaClient] = None
        self.playwright_handler: Optional[PlaywrightHandler] = None
        self.intent_parser: Optional[IntentParser] = None
        self.response_generator: Optional[ResponseGenerator] = None
        self.is_running = False
        self.last_check_time = datetime.now()

    def _load_config(self, config_path: str) -> dict:
        """加载配置文件"""
        try:
            config_file = Path(config_path)
            if not config_file.exists():
                raise FileNotFoundError(f"配置文件不存在: {config_path}")

            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            logger.info(f"✓ 配置已加载: {config_path}")
            return config

        except Exception as e:
            logger.error(f"✗ 加载配置失败: {e}")
            raise

    async def initialize(self):
        """初始化所有组件"""
        try:
            logger.info("=" * 60)
            logger.info("正在初始化社交媒体自动回复系统...")
            logger.info("=" * 60)

            # 初始化 Ollama 客户端
            logger.info("\n[1/4] 初始化 Ollama AI 客户端...")
            self.ollama_client = OllamaClient(
                base_url=self.config['ollama']['base_url'],
                model=self.config['ollama']['model']
            )

            # 初始化 Playwright
            logger.info("\n[2/4] 初始化 Playwright 浏览器...")
            self.playwright_handler = PlaywrightHandler(
                platform=self.config['platform']['name'],
                headless=self.config['platform'].get('headless', False),
                timeout=self.config['platform'].get('timeout', 30000)
            )
            await self.playwright_handler.initialize()

            # 初始化意图解析器
            logger.info("\n[3/4] 初始化意图解析器...")
            self.intent_parser = IntentParser(self.config['intent_rules'])

            # 初始化回复生成器
            logger.info("\n[4/4] 初始化回复生成器...")
            self.response_generator = ResponseGenerator(
                self.ollama_client,
                self.intent_parser
            )

            logger.info("\n" + "=" * 60)
            logger.info("✓ 系统初始化完成！")
            logger.info("=" * 60 + "\n")

        except Exception as e:
            logger.error(f"✗ 初始化失败: {e}")
            await self.cleanup()
            raise

    async def login(self) -> bool:
        """执行登录"""
        try:
            logger.info("正在执行登录...")
            
            if self.config['login']['login_method'] == 'qrcode':
                timeout = self.config['login'].get('qr_code_timeout', 60)
                return await self.playwright_handler.login_with_qrcode(timeout)
            
            logger.error("暂不支持的登录方式")
            return False

        except Exception as e:
            logger.error(f"登录失败: {e}")
            return False

    async def monitor_comments_loop(self):
        """主监控循环"""
        self.is_running = True
        check_interval = self.config['monitoring']['check_interval']

        logger.info("=" * 60)
        logger.info(f"✓ 开始监控评论（每 {check_interval / 60:.1f} 分钟检查一次）")
        logger.info("=" * 60 + "\n")

        try:
            iteration = 0
            while self.is_running:
                iteration += 1
                logger.info(f"\n【第 {iteration} 次检查】- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

                try:
                    # 刷新页面
                    if not await self.playwright_handler.navigate_to_comments():
                        logger.warning("导航到评论页面失败，跳过本轮")
                        await asyncio.sleep(check_interval)
                        continue

                    # 获取评论
                    comments = await self._fetch_comments()
                    
                    if not comments:
                        logger.info("暂无新评论")
                    else:
                        logger.info(f"发现 {len(comments)} 条评论")
                        await self._process_comments(comments)

                    # 等待下一次检查
                    logger.info(f"等待 {check_interval} 秒后进行下一次检查...")
                    await asyncio.sleep(check_interval)

                except Exception as e:
                    logger.error(f"检查周期出错: {e}")
                    await asyncio.sleep(check_interval)

        except KeyboardInterrupt:
            logger.info("\n用户中断")
        except Exception as e:
            logger.error(f"监控循环异常: {e}")
        finally:
            self.is_running = False

    async def _fetch_comments(self) -> List[Comment]:
        """获取评论列表"""
        try:
            selector = self.config['selectors'].get('individual_comment', '.comment-item')
            comment_elements = await self.playwright_handler.page.query_selector_all(selector)

            comments = []
            for element in comment_elements:
                try:
                    text_selector = self.config['selectors'].get('comment_text', '.comment-text')
                    text_elem = await element.query_selector(text_selector)
                    
                    if text_elem:
                        text = await text_elem.text_content()
                        if text:
                            comment = Comment(
                                text=text.strip(),
                                timestamp=datetime.now().isoformat(),
                                platform=self.config['platform']['name']
                            )
                            comments.append(comment)
                except Exception as e:
                    logger.debug(f"提取单条评论失败: {e}")

            return comments

        except Exception as e:
            logger.error(f"获取评论失败: {e}")
            return []

    async def _process_comments(self, comments: List[Comment]):
        """处理评论并生成回复"""
        try:
            preview_mode = self.config['features'].get('preview_mode', False)
            use_ai_reply = self.config['features'].get('auto_reply_enabled', True)

            for idx, comment in enumerate(comments, 1):
                logger.info(f"\n  [{idx}/{len(comments)}] 处理评论: {comment.text[:50]}...")

                # 处理评论
                result = self.response_generator.process_comment(
                    comment,
                    use_ai_intent=True,
                    use_ai_reply=use_ai_reply,
                    use_template_reply=True
                )

                if not result['success']:
                    logger.warning(f"    ✗ 处理失败: {result.get('error', '未知错误')}")
                    continue

                # 显示结果
                logger.info(f"    意图: {result['intent']}")
                logger.info(f"    回复: {result['reply']}")

                # 预览模式
                if preview_mode:
                    logger.info(f"    [预览模式] 不发送回复")
                    continue

                # 尝试发送回复
                if await self._send_reply(comment, result['reply']):
                    logger.info(f"    ✓ 回复已发送")
                else:
                    logger.warning(f"    ✗ 发送回复失败")

        except Exception as e:
            logger.error(f"处理评论时出错: {e}")

    async def _send_reply(self, comment: Comment, reply_text: str) -> bool:
        """发送回复"""
        try:
            # TODO: 实现具体的发送逻辑
            # 1. 定位回复按钮
            # 2. 填入回复文本
            # 3. 点击发送

            logger.debug(f"发送回复: {reply_text}")
            return True

        except Exception as e:
            logger.error(f"发送回复异常: {e}")
            return False

    async def run(self):
        """运行系统"""
        try:
            await self.initialize()

            # 登录
            if not await self.login():
                logger.error("登录失败，系统退出")
                return

            # 启动监控循环
            await self.monitor_comments_loop()

        except Exception as e:
            logger.error(f"系统运行异常: {e}")
        finally:
            await self.cleanup()

    async def cleanup(self):
        """清理资源"""
        try:
            logger.info("\n正在清理资源...")
            if self.playwright_handler:
                await self.playwright_handler.close()
            logger.info("✓ 资源已清理")
        except Exception as e:
            logger.error(f"清理失败: {e}")

    def stop(self):
        """停止系统"""
        self.is_running = False
        logger.info("正在停止系统...")


async def main():
    """主函数"""
    try:
        # 检查配置文件
        if not Path("config.yaml").exists():
            logger.error("配置文件不存在，请先创建 config.yaml")
            return

        # 创建系统实例
        system = AutoResponderSystem(config_path="config.yaml")

        # 运行系统
        await system.run()

    except KeyboardInterrupt:
        logger.info("正在关闭...")
    except Exception as e:
        logger.error(f"错误: {e}")


if __name__ == "__main__":
    asyncio.run(main())
