"""
翻译服务模块
支持自动语言检测和翻译
"""
import logging
from typing import Optional
from langdetect import detect, LangDetectException
from openai import OpenAI
from src.config_loader import config

logger = logging.getLogger(__name__)


class Translator:
    """翻译服务类"""

    def __init__(self, model_id: str = None):
        """
        初始化翻译服务

        Args:
            model_id: 翻译模型ID，默认使用配置中的默认模型
        """
        if model_id is None:
            model_id = config.get_default_translation_model()

        self.model_config = config.get_model_config(model_id, 'translation')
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
            logger.info(f"翻译服务初始化: Claude模型={self.model_config['model_name']}")
        else:
            # 使用OpenAI客户端
            self.client = OpenAI(
                api_key=self.provider_config['api_key'],
                base_url=self.provider_config.get('base_url')
            )
            logger.info(f"翻译服务初始化: OpenAI兼容模型={self.model_config['model_name']}")

        self.model_name = self.model_config['model_name']
        self.temperature = self.model_config['temperature']
        self.max_tokens = self.model_config['max_tokens']

        logger.info(f"翻译服务初始化: 模型={self.model_name}")

    def detect_language(self, text: str) -> str:
        """
        自动检测文本语言

        Args:
            text: 待检测文本

        Returns:
            语言代码 (ja: 日语, zh-cn: 中文, en: 英语等)
        """
        try:
            lang = detect(text)
            logger.debug(f"检测到语言: {lang}")

            # 标准化语言代码
            if lang == 'ja':
                return 'Japanese'
            elif lang in ['zh-cn', 'zh-tw', 'zh']:
                return 'Chinese'
            elif lang == 'ko':
                return 'Korean'
            else:
                return 'Unknown'

        except LangDetectException as e:
            logger.warning(f"语言检测失败: {e}, 默认为日语")
            return 'Japanese'

    def translate(
        self,
        text: str,
        source_lang: str = None,
        target_lang: str = "English"
    ) -> Optional[str]:
        """
        翻译文本

        Args:
            text: 待翻译文本
            source_lang: 源语言，如果为None则自动检测
            target_lang: 目标语言，默认英语

        Returns:
            翻译后的文本，失败返回None
        """
        if not text or text.strip() == '':
            logger.warning("翻译文本为空")
            return None

        # 自动检测源语言
        if source_lang is None:
            source_lang = self.detect_language(text)

        logger.debug(f"翻译: {source_lang} -> {target_lang}")

        try:
            # 加载Prompt模板
            template = config.load_prompt_template(
                self.model_config['system_prompt_template']
            )
            prompt = template.render(
                source_lang=source_lang,
                source_text=text
            )

            # 调用OpenAI API
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

            translation = response.choices[0].message.content.strip()
            logger.info(f"翻译成功: {len(text)} 字符 -> {len(translation)} 字符")
            return translation

        except Exception as e:
            logger.error(f"翻译失败: {e}")
            return None

    def batch_translate(
        self,
        texts: list,
        source_lang: str = None,
        target_lang: str = "English"
    ) -> list:
        """
        批量翻译

        Args:
            texts: 待翻译文本列表
            source_lang: 源语言
            target_lang: 目标语言

        Returns:
            翻译结果列表
        """
        logger.info(f"批量翻译: {len(texts)} 条文本")
        results = []

        for i, text in enumerate(texts):
            logger.debug(f"翻译进度: {i+1}/{len(texts)}")
            translation = self.translate(text, source_lang, target_lang)
            results.append(translation)

        success_count = sum(1 for r in results if r is not None)
        logger.info(f"批量翻译完成: 成功 {success_count}/{len(texts)}")

        return results


# 全局翻译服务实例
translator = None


def get_translator() -> Translator:
    """获取全局翻译服务实例"""
    global translator
    if translator is None:
        translator = Translator()
    return translator
