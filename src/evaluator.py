"""
AI评估服务模块
使用LLM自动评估对话质量
"""
import logging
import json
from typing import Dict, List, Any, Optional
from openai import OpenAI
from src.config_loader import config

logger = logging.getLogger(__name__)


class AIEvaluator:
    """AI评估服务类"""

    def __init__(self, model_id: str = None):
        """
        初始化AI评估服务

        Args:
            model_id: 评估模型ID，默认使用配置中的默认模型
        """
        if model_id is None:
            model_id = config.get_default_evaluation_model()

        self.model_config = config.get_model_config(model_id, 'evaluation')
        self.provider_config = self.model_config['provider_config']

        # 根据provider初始化不同的客户端
        provider_name = self.model_config['provider']

        if provider_name == 'claude':
            # 使用Claude适配器
            from src.claude_adapter import ClaudeClient
            self.client = ClaudeClient(
                api_key=self.provider_config['api_key'],
                base_url=self.provider_config.get('base_url'),
                timeout=self.provider_config.get('timeout', 120)
            )
            logger.info(f"AI评估服务初始化: Claude模型={self.model_config['model_name']}")
        else:
            # 使用OpenAI客户端
            self.client = OpenAI(
                api_key=self.provider_config['api_key'],
                base_url=self.provider_config.get('base_url')
            )
            logger.info(f"AI评估服务初始化: OpenAI兼容模型={self.model_config['model_name']}")

        self.model_name = self.model_config['model_name']
        self.temperature = self.model_config['temperature']
        self.max_tokens = self.model_config['max_tokens']

        # 加载评估维度
        self.dimensions = config.get_evaluation_dimensions()

        logger.info(f"AI评估服务初始化: 模型={self.model_name}")

    def evaluate_conversation(self, turns: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        评估对话质量

        Args:
            turns: 对话轮次列表，每个元素包含 role, content_en 等字段

        Returns:
            评估结果字典，包含各维度分数、问题列表等
        """
        if not turns:
            logger.warning("对话轮次为空，无法评估")
            return None

        logger.info(f"开始AI评估，共 {len(turns)} 轮对话")

        try:
            # 准备对话数据（只使用英文翻译）
            conversation = []
            for turn in turns:
                conversation.append({
                    'role': turn['role'],
                    'content_en': turn.get('content_en', turn.get('content_ja', ''))
                })

            # 加载Prompt模板
            template = config.load_prompt_template(
                self.model_config['system_prompt_template']
            )
            prompt = template.render(
                conversation=conversation,
                dimensions=self.dimensions
            )

            # 调用LLM API
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content.strip()
            logger.debug(f"AI评估原始响应: {result_text[:200]}...")

            # 解析JSON结果
            result = json.loads(result_text)

            # 验证结果格式
            required_fields = ['overall_score', 'dimensions', 'detected_issues', 'summary']
            if not all(field in result for field in required_fields):
                logger.error(f"AI评估结果格式不完整: {result.keys()}")
                return None

            logger.info(f"AI评估完成: 总分={result['overall_score']}")
            return result

        except json.JSONDecodeError as e:
            logger.error(f"AI评估结果JSON解析失败: {e}")
            return None
        except Exception as e:
            logger.error(f"AI评估失败: {e}")
            return None

    def batch_evaluate(self, conversations: List[List[Dict[str, Any]]]) -> List[Optional[Dict]]:
        """
        批量评估多个对话

        Args:
            conversations: 对话列表，每个对话是轮次列表

        Returns:
            评估结果列表
        """
        logger.info(f"批量AI评估: {len(conversations)} 个对话")
        results = []

        for i, turns in enumerate(conversations):
            logger.debug(f"评估进度: {i+1}/{len(conversations)}")
            result = self.evaluate_conversation(turns)
            results.append(result)

        success_count = sum(1 for r in results if r is not None)
        logger.info(f"批量评估完成: 成功 {success_count}/{len(conversations)}")

        return results


# 全局评估服务实例
evaluator = None


def get_evaluator() -> AIEvaluator:
    """获取全局AI评估服务实例"""
    global evaluator
    if evaluator is None:
        evaluator = AIEvaluator()
    return evaluator
