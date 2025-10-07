"""
Claude API 适配器
将Claude API适配为OpenAI兼容接口
"""
import logging
from typing import List, Dict, Any
from anthropic import Anthropic

logger = logging.getLogger(__name__)


class ClaudeClient:
    """Claude API客户端适配器（兼容OpenAI接口）"""

    def __init__(self, api_key: str, base_url: str = None, **kwargs):
        """
        初始化Claude客户端

        Args:
            api_key: Claude API密钥
            base_url: API端点（可选）
            **kwargs: 其他配置参数
        """
        self.client = Anthropic(api_key=api_key)
        self.timeout = kwargs.get('timeout', 120)
        logger.info("Claude API客户端初始化成功")

    @property
    def chat(self):
        """返回chat属性（兼容OpenAI SDK）"""
        return self

    @property
    def completions(self):
        """返回completions属性（兼容OpenAI SDK）"""
        return self

    def create(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 4000,
        response_format: Dict = None,
        **kwargs
    ) -> Any:
        """
        创建对话补全（兼容OpenAI接口）

        Args:
            model: 模型名称
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            response_format: 响应格式（如果是JSON）

        Returns:
            兼容OpenAI格式的响应对象
        """
        try:
            # 分离system和user消息
            system_message = None
            conversation_messages = []

            for msg in messages:
                if msg['role'] == 'system':
                    system_message = msg['content']
                else:
                    conversation_messages.append({
                        'role': msg['role'],
                        'content': msg['content']
                    })

            # 如果没有system消息但第一条是user，使用默认system
            if not system_message and conversation_messages:
                system_message = "You are a helpful assistant."

            # 调用Claude API
            response = self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_message,
                messages=conversation_messages
            )

            # 转换为OpenAI兼容格式
            content = response.content[0].text

            # 创建兼容OpenAI的响应对象
            class OpenAICompatibleResponse:
                def __init__(self, content):
                    self.choices = [type('obj', (object,), {
                        'message': type('obj', (object,), {
                            'content': content
                        })()
                    })()]

            logger.debug(f"Claude API调用成功: {len(content)} 字符")
            return OpenAICompatibleResponse(content)

        except Exception as e:
            logger.error(f"Claude API调用失败: {e}")
            raise
