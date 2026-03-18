"""
Ollama 本地 AI 客户端
用于意图识别和生成自然回复
"""

import json
import logging
import requests
from typing import Dict, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen:7b"):
        """
        初始化 Ollama 客户端
        
        Args:
            base_url: Ollama 服务地址
            model: 使用的模型名称
        """
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_endpoint = f"{self.base_url}/api/generate"
        self._verify_connection()

    def _verify_connection(self) -> bool:
        """验证 Ollama 服务连接"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json()
                logger.info(f"✓ Ollama 连接成功。可用模型: {[m['name'] for m in models.get('models', [])]}")
                return True
        except Exception as e:
            logger.error(f"✗ Ollama 连接失败: {e}")
            logger.error(f"  请确保 Ollama 已启动: ollama serve")
            raise

    def _parse_json_response(self, text: str) -> Optional[Dict]:
        """
        尝试从文本中提取 JSON
        
        Args:
            text: 文本内容
            
        Returns:
            解析后的字典或 None
        """
        try:
            # 直接解析
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 寻找 JSON 块
        import re
        json_match = re.search(r'\{[^{}]*\}', text)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        return None

    def identify_intent(self, comment: str, system_prompt: str) -> Tuple[str, str, str]:
        """
        识别评论的意图
        
        Args:
            comment: 评论文本
            system_prompt: 系统提示
            
        Returns:
            (intent, reason, raw_response) 意图、原因、原始响应
        """
        try:
            user_message = f"请分析这条评论的意图：\n{comment}"

            response = requests.post(
                self.api_endpoint,
                json={
                    "model": self.model,
                    "prompt": f"{system_prompt}\n\n用户: {user_message}",
                    "stream": False,
                    "temperature": 0.3,  # 降低温度获得更一致的结果
                },
                timeout=60,
            )

            if response.status_code == 200:
                result = response.json()
                raw_response = result.get("response", "").strip()
                logger.debug(f"Ollama 原始响应: {raw_response}")

                # 尝试解析 JSON
                parsed = self._parse_json_response(raw_response)
                if parsed and "intent" in parsed:
                    intent = parsed["intent"]
                    reason = parsed.get("reason", "")
                    logger.info(f"✓ 意图识别成功: {intent} ({reason})")
                    return intent, reason, raw_response

                # 如果没有 JSON，尝试从文本中提取意图
                logger.warning(f"未能解析 JSON，尝试文本提取")
                if "price" in raw_response.lower():
                    return "price_inquiry", "从文本提取", raw_response
                elif "praise" in raw_response.lower() or "好" in raw_response:
                    return "praise", "从文本提取", raw_response
                else:
                    return "other", "默认意图", raw_response

            else:
                logger.error(f"Ollama API 错误 {response.status_code}: {response.text}")
                return "other", "API 错误", ""

        except Exception as e:
            logger.error(f"意图识别失败: {e}")
            return "other", f"错误: {str(e)}", ""

    def generate_reply(self, comment: str, intent: str, context: Optional[str] = None) -> str:
        """
        基于意图生成自然回复
        
        Args:
            comment: 原始评论
            intent: 识别出的意图
            context: 额外上下文
            
        Returns:
            生成的回复内容
        """
        try:
            system_message = f"""你是一个聪明的社交媒体回复助手。
根据评论意图生成自然、友好的回复。
- 回复应该简洁（不超过50个字）
- 语气要真诚，像真人一样
- 使用适当的emoji

意图类型: {intent}
原始评论: {comment}
"""

            if context:
                system_message += f"\n上下文: {context}"

            prompt = f"{system_message}\n\n请只生成回复内容，不要其他说明:"

            response = requests.post(
                self.api_endpoint,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": 0.7,  # 稍高的创意度
                },
                timeout=60,
            )

            if response.status_code == 200:
                result = response.json()
                reply = result.get("response", "").strip()
                logger.info(f"✓ 生成回复: {reply}")
                return reply
            else:
                logger.error(f"回复生成失败: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"生成回复时出错: {e}")
            return None

    def batch_analyze(self, comments: list) -> list:
        """
        批量分析多条评论
        
        Args:
            comments: 评论列表
            
        Returns:
            分析结果列表
        """
        results = []
        for comment in comments:
            try:
                intent, reason, _ = self.identify_intent(comment, "")
                results.append({
                    "comment": comment,
                    "intent": intent,
                    "reason": reason,
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"批量分析失败: {e}")
                results.append({
                    "comment": comment,
                    "intent": "error",
                    "reason": str(e)
                })
        return results


# 测试函数
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    try:
        client = OllamaClient()
        
        # 测试意图识别
        test_comment = "这个产品多少钱？"
        intent, reason, response = client.identify_intent(
            test_comment,
            "识别评论意图: price_inquiry(价格询问), praise(夸奖), question(提问), complaint(投诉), other(其他)"
        )
        print(f"\n评论: {test_comment}")
        print(f"意图: {intent}")
        print(f"原因: {reason}")
        
        # 测试回复生成
        reply = client.generate_reply(test_comment, intent)
        print(f"回复: {reply}")
        
    except Exception as e:
        print(f"错误: {e}")
