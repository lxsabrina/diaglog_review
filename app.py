"""
对话LLM模型评估系统 - 主应用入口
"""
import gradio as gr
import logging

# 初始化日志
from src.logging_config import setup_logging
setup_logging()

logger = logging.getLogger(__name__)

# 初始化数据库
from src.database_schema import init_database
init_database()

# 导入UI组件
from ui.import_tab import create_import_tab
from ui.review_tab import create_review_tab
from ui.review_tab_v2 import create_review_tab_v2  # 对比模式
from ui.benchmark_tab import create_benchmark_tab  # Benchmark评估
from ui.dashboard_tab import create_dashboard_tab
from ui.config_tab import create_config_tab


def create_app():
    """创建Gradio应用"""

    logger.info("创建Gradio应用")

    # 自定义CSS，优化长对话显示
    custom_css = """
    .scrollable-conversation {
        overflow-y: auto !important;
        max-height: 600px !important;
    }
    .scrollable-conversation .prose {
        max-height: none !important;
    }
    """

    with gr.Blocks(
        title="Dialogues Review",
        theme=gr.themes.Soft(),
        css=custom_css
    ) as app:
        gr.Markdown("# Dialogues Review")
        gr.Markdown("支持对话数据导入、翻译、AI评估、人工标注和统计分析")

        # 创建各个Tab
        create_import_tab()
        create_review_tab()  # 原版评审Tab
        create_review_tab_v2()  # 对比模式评审Tab
        create_benchmark_tab()  # Benchmark评估Tab
        create_dashboard_tab()
        create_config_tab()  # 配置管理Tab

        gr.Markdown("---")
        gr.Markdown("v1.0.0 | Powered by Gradio & OpenAI")

    return app


if __name__ == "__main__":
    logger.info("=" * 80)
    logger.info("Dialogues Review 启动")
    logger.info("=" * 80)

    app = create_app()

    # 启动应用
    app.launch(
        server_name="0.0.0.0",
        server_port=8060,
        share=False,
        show_error=True
    )
