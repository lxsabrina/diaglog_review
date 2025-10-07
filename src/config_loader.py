"""
配置加载器模块
负责加载和管理所有YAML配置文件和Jinja2模板
"""
import yaml
import os
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from jinja2 import Environment, FileSystemLoader, Template
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class ConfigLoader:
    """配置加载器"""

    def __init__(self, config_dir: str = "config"):
        """
        初始化配置加载器

        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = Path(config_dir)
        load_dotenv()  # 加载.env文件
        logger.info(f"配置加载器初始化，配置目录: {self.config_dir}")

        # 缓存配置
        self._cache = {}

    def load_yaml(self, filename: str, use_cache: bool = True) -> Dict[str, Any]:
        """
        加载YAML配置文件，支持环境变量替换

        Args:
            filename: 配置文件名
            use_cache: 是否使用缓存

        Returns:
            配置字典
        """
        if use_cache and filename in self._cache:
            logger.debug(f"从缓存加载配置: {filename}")
            return self._cache[filename]

        filepath = self.config_dir / filename
        logger.info(f"加载配置文件: {filepath}")

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                # 替换环境变量 ${VAR_NAME}
                content = self._replace_env_vars(content)
                config = yaml.safe_load(content)

            if use_cache:
                self._cache[filename] = config

            logger.debug(f"配置文件加载成功: {filename}")
            return config

        except FileNotFoundError:
            logger.error(f"配置文件不存在: {filepath}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"YAML解析错误: {filepath}, 错误: {e}")
            raise

    def _replace_env_vars(self, content: str) -> str:
        """
        替换字符串中的环境变量

        Args:
            content: 原始内容

        Returns:
            替换后的内容
        """
        pattern = r'\$\{([^}]+)\}'

        def replacer(match):
            var_name = match.group(1)
            value = os.getenv(var_name)
            if value is None:
                logger.warning(f"环境变量未设置: {var_name}")
                return match.group(0)
            return value

        return re.sub(pattern, replacer, content)

    def load_prompt_template(self, template_name: str) -> Template:
        """
        加载Prompt模板

        Args:
            template_name: 模板文件名

        Returns:
            Jinja2 Template对象
        """
        logger.debug(f"加载Prompt模板: {template_name}")
        prompts_dir = self.config_dir / 'prompts'
        env = Environment(loader=FileSystemLoader(prompts_dir))
        template = env.get_template(template_name)
        return template

    def get_app_config(self) -> Dict[str, Any]:
        """获取应用配置"""
        return self.load_yaml('app_config.yaml')

    def get_issue_categories(self) -> List[Dict[str, Any]]:
        """获取问题分类列表"""
        config = self.load_yaml('issue_tags.yaml')
        return config['issue_categories']

    def get_severity_levels(self) -> List[Dict[str, Any]]:
        """获取严重程度列表"""
        config = self.load_yaml('issue_tags.yaml')
        return config['severity_levels']

    def get_quick_tags(self) -> List[Dict[str, Any]]:
        """获取快速标签"""
        config = self.load_yaml('issue_tags.yaml')
        return config.get('quick_tags', [])

    def get_model_config(self, model_id: str, model_type: str = 'dialog') -> Dict[str, Any]:
        """
        获取指定模型配置

        Args:
            model_id: 模型ID
            model_type: 模型类型 (translation|evaluation|dialog)

        Returns:
            模型配置字典

        Raises:
            ValueError: 模型ID不存在
        """
        config = self.load_yaml('models.yaml')
        models_key = f'{model_type}_models'

        # 获取models列表
        if models_key in config:
            models_config = config[models_key]
            if 'models' in models_config:
                models_list = models_config['models']
            else:
                models_list = models_config if isinstance(models_config, list) else []
        else:
            logger.error(f"模型类型不存在: {models_key}")
            raise ValueError(f"Invalid model type: {model_type}")

        # 查找模型
        for model in models_list:
            if model['id'] == model_id:
                # 合并provider配置
                provider_name = model['provider']
                provider_config = config['providers'][provider_name]
                result = {**model, 'provider_config': provider_config}
                logger.debug(f"获取模型配置: {model_id}")
                return result

        logger.error(f"模型不存在: {model_id} in {models_key}")
        raise ValueError(f"Model {model_id} not found in {models_key}")

    def get_default_translation_model(self) -> str:
        """获取默认翻译模型ID"""
        config = self.load_yaml('models.yaml')
        return config['translation_models']['default']

    def get_default_evaluation_model(self) -> str:
        """获取默认评估模型ID"""
        config = self.load_yaml('models.yaml')
        return config['evaluation_models']['default']

    def get_evaluation_dimensions(self) -> List[Dict[str, Any]]:
        """获取评估维度配置"""
        config = self.load_yaml('evaluation_dimensions.yaml')
        return config['dimensions']

    def get_grade_levels(self) -> List[Dict[str, Any]]:
        """获取评分等级配置"""
        config = self.load_yaml('evaluation_dimensions.yaml')
        return config['grade_levels']

    def clear_cache(self):
        """清除配置缓存"""
        self._cache.clear()
        logger.info("配置缓存已清除")


# 全局配置实例
config = ConfigLoader()
