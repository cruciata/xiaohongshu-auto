"""
意图解析和回复生成协调器
"""

import logging
from typing import Dict, Optional, Tuple
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


class CommentIntent(Enum):
    """评论意图枚举"""
    PRICE_INQUIRY = "price_inquiry"       # 价格询问
    PRAISE = "praise"                      # 夸奖/好评
    QUESTION = "question"                  # 提问
    COMPLAINT = "complaint"                # 投诉/负面
    OTHER = "other"                        # 其他
    ERROR = "error"                        # 错误


@dataclass
class Comment:
    """评论数据类"""
    text: str
    timestamp: str
    platform: str
    replied: bool = False
    intent: Optional[str] = None
    reply_text: Optional[str] = None


class IntentParser:
    """意图解析器"""

    def __init__(self, rules: Dict):
        """
        初始化意图解析器
        
        Args:
            rules: 配置中的 intent_rules 部分
        """
        self.rules = rules
        self.system_prompt = rules.get("system_prompt", "")
        self.responses = rules.get("responses", {})

    def parse_intent(
        self,
        comment_text: str,
        ollama_client,
        use_ai: bool = True
    ) -> Tuple[str, str, str]:
        """
        使用 AI 解析意图
        
        Args:
            comment_text: 评论文本
            ollama_client: Ollama 客户端实例
            use_ai: 是否使用 AI（如果 False，使用规则匹配）
            
        Returns:
            (intent, reason, raw_response)
        """
        if use_ai:
            # 使用本地 AI 识别
            return ollama_client.identify_intent(comment_text, self.system_prompt)
        else:
            # 使用规则匹配
            return self._rule_based_intent(comment_text)

    def _rule_based_intent(self, text: str) -> Tuple[str, str, str]:
        """基于规则的意图识别（备选方案）"""
        text_lower = text.lower()

        # 价格询问
        if any(word in text_lower for word in ["多少钱", "价格", "费用", "多少", "免费", "支付", "价钱"]):
            return CommentIntent.PRICE_INQUIRY.value, "关键词匹配", text

        # 夸奖
        if any(word in text_lower for word in ["好", "赞", "不错", "棒", "很好", "喜欢", "爱", "完美"]):
            return CommentIntent.PRAISE.value, "关键词匹配", text

        # 投诉
        if any(word in text_lower for word in ["差", "烂", "投诉", "退款", "问题", "有问题", "不好"]):
            return CommentIntent.COMPLAINT.value, "关键词匹配", text

        # 提问
        if any(word in text_lower for word in ["？", "？", "怎么", "怎样", "如何", "什么", "为什么", "哪里"]):
            return CommentIntent.QUESTION.value, "关键词匹配", text

        return CommentIntent.OTHER.value, "默认类型", text

    def get_response_template(self, intent: str) -> str:
        """
        根据意图获取回复模板
        
        Args:
            intent: 意图类型
            
        Returns:
            回复模板
        """
        return self.responses.get(intent, self.responses.get("other", "感谢评论！"))


class ResponseGenerator:
    """回复生成器"""

    def __init__(self, ollama_client, intent_parser: IntentParser):
        """
        初始化回复生成器
        
        Args:
            ollama_client: Ollama 客户端
            intent_parser: 意图解析器
        """
        self.ollama_client = ollama_client
        self.intent_parser = intent_parser

    def generate_reply(
        self,
        comment: Comment,
        use_template: bool = False,
        use_ai: bool = True
    ) -> Optional[str]:
        """
        生成回复
        
        Args:
            comment: 评论对象
            use_template: 是否使用模板
            use_ai: 是否使用 AI 生成
            
        Returns:
            生成的回复文本
        """
        try:
            if use_template:
                # 使用模板快速回复
                template = self.intent_parser.get_response_template(comment.intent)
                logger.info(f"使用模板: {template}")
                return template

            elif use_ai:
                # 使用 AI 生成更自然的回复
                reply = self.ollama_client.generate_reply(
                    comment.text,
                    comment.intent,
                    context=f"平台: {comment.platform}"
                )
                return reply

            else:
                # 返回模板作为备选
                return self.intent_parser.get_response_template(comment.intent)

        except Exception as e:
            logger.error(f"生成回复失败: {e}")
            return None

    def process_comment(
        self,
        comment: Comment,
        use_ai_intent: bool = True,
        use_ai_reply: bool = True,
        use_template_reply: bool = True
    ) -> Dict:
        """
        完整处理一条评论
        
        Args:
            comment: 评论对象
            use_ai_intent: 是否用 AI 识别意图
            use_ai_reply: 是否用 AI 生成回复
            use_template_reply: 如果 AI 失败，是否使用模板
            
        Returns:
            处理结果字典
        """
        result = {
            "comment_text": comment.text,
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "intent_reason": None,
            "reply": None,
            "success": False,
            "error": None
        }

        try:
            # 第一步：识别意图
            intent, reason, _ = self.intent_parser.parse_intent(
                comment.text,
                self.ollama_client,
                use_ai=use_ai_intent
            )
            comment.intent = intent
            result["intent"] = intent
            result["intent_reason"] = reason

            logger.info(f"评论意图: {intent} ({reason})")

            # 第二步：生成回复
            if use_ai_reply:
                reply = self.ollama_client.generate_reply(
                    comment.text,
                    intent,
                    f"平台: {comment.platform}"
                )
                if reply:
                    comment.reply_text = reply
                    result["reply"] = reply
                    result["success"] = True
                    logger.info(f"生成回复: {reply}")
                    return result

            # 第三步：如果 AI 失败，使用模板
            if use_template_reply:
                template = self.intent_parser.get_response_template(intent)
                comment.reply_text = template
                result["reply"] = template
                result["success"] = True
                logger.info(f"使用模板: {template}")
                return result

            result["error"] = "无法生成回复"
            return result

        except Exception as e:
            logger.error(f"处理评论失败: {e}")
            result["error"] = str(e)
            return result


# 示例使用
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)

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

    parser = IntentParser(rules)

    # 测试基于规则的意图识别
    test_comments = [
        "这个产品多少钱？",
        "太好了，爱死了！",
        "产品质量太差了，要退款"
    ]

    for comment_text in test_comments:
        intent, reason, _ = parser.parse_intent(comment_text, None, use_ai=False)
        template = parser.get_response_template(intent)
        print(f"\n评论: {comment_text}")
        print(f"意图: {intent}")
        print(f"回复: {template}")
