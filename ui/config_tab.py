"""
配置管理Tab
支持关键字段配置和SystemPrompt配置
"""
import gradio as gr
import logging
import yaml
from pathlib import Path
from src.config_loader import config

logger = logging.getLogger(__name__)


def create_config_tab():
    """创建配置管理Tab"""

    with gr.Tab("配置管理"):
        gr.Markdown("## 系统配置管理")

        with gr.Tabs():
            # Tab 1: 关键字段配置
            with gr.Tab("关键字段配置"):
                gr.Markdown("### Excel导入必需字段")

                # 读取当前配置
                app_config = config.get_app_config()
                required_cols = app_config['data']['excel']['required_columns']
                optional_cols = app_config['data']['excel']['optional_columns']

                required_fields = gr.Textbox(
                    label="必需字段（逗号分隔）",
                    value=", ".join(required_cols),
                    lines=2
                )

                optional_fields = gr.Textbox(
                    label="可选字段（逗号分隔）",
                    value=", ".join(optional_cols),
                    lines=3
                )

                gr.Markdown("### 翻译配置")
                translation_config = app_config['data']['translation']

                translation_enabled = gr.Checkbox(
                    label="启用翻译",
                    value=translation_config['enabled']
                )

                auto_translate = gr.Checkbox(
                    label="导入时自动翻译",
                    value=translation_config['auto_translate_on_import']
                )

                batch_size = gr.Slider(
                    minimum=1,
                    maximum=50,
                    step=1,
                    value=translation_config['batch_size'],
                    label="翻译批次大小"
                )

                save_fields_btn = gr.Button("保存字段配置", variant="primary")
                fields_status = gr.Textbox(label="状态", lines=2)

                def save_field_config(req, opt, trans_en, auto_trans, batch):
                    """保存字段配置"""
                    try:
                        # 读取配置文件
                        config_path = Path("config/app_config.yaml")
                        with open(config_path, 'r', encoding='utf-8') as f:
                            cfg = yaml.safe_load(f)

                        # 更新配置
                        cfg['data']['excel']['required_columns'] = [c.strip() for c in req.split(',')]
                        cfg['data']['excel']['optional_columns'] = [c.strip() for c in opt.split(',')]
                        cfg['data']['translation']['enabled'] = trans_en
                        cfg['data']['translation']['auto_translate_on_import'] = auto_trans
                        cfg['data']['translation']['batch_size'] = int(batch)

                        # 写回文件
                        with open(config_path, 'w', encoding='utf-8') as f:
                            yaml.dump(cfg, f, allow_unicode=True, default_flow_style=False)

                        # 清除缓存
                        config.clear_cache()

                        return "✅ 配置保存成功！需要重启应用生效"
                    except Exception as e:
                        logger.error(f"保存配置失败: {e}")
                        return f"❌ 保存失败: {e}"

                save_fields_btn.click(
                    fn=save_field_config,
                    inputs=[required_fields, optional_fields, translation_enabled, auto_translate, batch_size],
                    outputs=[fields_status]
                )

            # Tab 2: 翻译配置
            with gr.Tab("翻译配置"):
                gr.Markdown("### 翻译功能统一管理")
                gr.Markdown("配置翻译模型和各模块的翻译开关")

                with gr.Tabs():
                    # 子Tab 1: 翻译开关配置
                    with gr.Tab("翻译开关"):
                        # 翻译模型选择
                        models_config_trans = config.load_yaml('models.yaml')
                        translation_models = [(m['name'], m['id']) for m in models_config_trans.get('translation_models', {}).get('models', [])]

                        default_trans_model = gr.Dropdown(
                            label="默认翻译模型",
                            choices=translation_models,
                            value=models_config_trans.get('translation_models', {}).get('default'),
                            info="选择用于自动翻译的默认模型"
                        )

                        gr.Markdown("---\n### 翻译开关配置")

                        enable_translation = gr.Checkbox(
                            label="启用自动翻译",
                            value=True,
                            info="总开关：关闭后所有模块不进行自动翻译"
                        )

                        gr.Markdown("#### 各模块翻译开关")

                        enable_review_translation = gr.Checkbox(
                            label="对话评审 - 自动翻译",
                            value=True,
                            info="在对话评审Tab加载对话时自动翻译"
                        )

                        enable_comparison_translation = gr.Checkbox(
                            label="模型对比 - 自动翻译",
                            value=True,
                            info="在模型对比Tab加载对话时自动翻译"
                        )

                        enable_benchmark_translation = gr.Checkbox(
                            label="Benchmark评估 - 自动翻译",
                            value=True,
                            info="在Benchmark评估时自动翻译测试数据"
                        )

                        gr.Markdown("---\n### 翻译策略")

                        translation_strategy = gr.Radio(
                            choices=[
                                "仅翻译未翻译内容",
                                "重新翻译所有内容",
                                "跳过已翻译内容"
                            ],
                            value="仅翻译未翻译内容",
                            label="翻译策略"
                        )

                        batch_translate_size = gr.Slider(
                            minimum=1,
                            maximum=50,
                            step=1,
                            value=10,
                            label="批量翻译批次大小",
                            info="一次翻译多少条对话"
                        )

                        save_translation_config_btn = gr.Button("保存翻译配置", variant="primary")
                        translation_config_status = gr.Textbox(label="状态", lines=2)

                    # 子Tab 2: 翻译服务代码编辑
                    with gr.Tab("翻译服务代码"):
                        gr.Markdown("### 编辑翻译服务实现")
                        gr.Markdown("根据选择的翻译模型，显示对应的API适配器实现文件")

                        gr.Markdown("---\n### 当前选择的翻译模型")

                        current_translation_model_info = gr.Markdown(
                            f"**默认翻译模型:** {models_config_trans.get('translation_models', {}).get('default')}\n\n"
                            "**对应实现文件:** 根据provider类型确定"
                        )

                        translator_file_selector = gr.Dropdown(
                            label="选择文件",
                            choices=[
                                ("src/translator.py - 翻译服务", "src/translator.py"),
                                ("src/claude_adapter.py - Claude适配器", "src/claude_adapter.py"),
                            ],
                            value="src/translator.py"
                        )

                        load_translator_code_btn = gr.Button("加载代码", size="sm")

                        translator_code_editor = gr.Code(
                            label="代码编辑器",
                            language="python",
                            lines=30,
                            value="# 点击\"加载代码\"按钮加载文件内容"
                        )

                        with gr.Row():
                            save_translator_code_btn = gr.Button("保存代码", variant="primary")
                            translator_code_status = gr.Textbox(label="状态", lines=1, scale=2)

                        gr.Markdown("---\n### 实现文件说明")
                        gr.Markdown("""
                        **文件对应关系:**
                        - **OpenAI/本地DeepSeek**: `src/translator.py` (使用OpenAI兼容接口)
                        - **Claude API**: `src/claude_adapter.py` (Anthropic Claude适配器)

                        **修改说明:**
                        - 修改代码后需要**重启应用**才能生效
                        - 建议先备份原文件
                        - 可以自定义API调用逻辑、重试策略等
                        """)

                def save_translation_config(
                    default_model, enable_trans, enable_review, enable_comparison,
                    enable_benchmark, strategy, batch_size
                ):
                    """保存翻译配置"""
                    try:
                        # 读取并更新app_config.yaml
                        app_config_path = Path("config/app_config.yaml")
                        with open(app_config_path, 'r', encoding='utf-8') as f:
                            app_cfg = yaml.safe_load(f)

                        app_cfg['data']['translation']['enabled'] = enable_trans
                        app_cfg['data']['translation']['batch_size'] = int(batch_size)

                        # 保存模块开关到新字段
                        if 'translation_modules' not in app_cfg['data']['translation']:
                            app_cfg['data']['translation']['translation_modules'] = {}

                        app_cfg['data']['translation']['translation_modules'] = {
                            'review': enable_review,
                            'comparison': enable_comparison,
                            'benchmark': enable_benchmark
                        }
                        app_cfg['data']['translation']['strategy'] = strategy

                        with open(app_config_path, 'w', encoding='utf-8') as f:
                            yaml.dump(app_cfg, f, allow_unicode=True, default_flow_style=False)

                        # 更新models.yaml中的默认翻译模型
                        models_config_path = Path("config/models.yaml")
                        with open(models_config_path, 'r', encoding='utf-8') as f:
                            models_cfg = yaml.safe_load(f)

                        models_cfg['translation_models']['default'] = default_model

                        with open(models_config_path, 'w', encoding='utf-8') as f:
                            yaml.dump(models_cfg, f, allow_unicode=True, default_flow_style=False)

                        # 清除缓存
                        config.clear_cache()

                        return "✅ 翻译配置保存成功！"
                    except Exception as e:
                        logger.error(f"保存翻译配置失败: {e}")
                        return f"❌ 保存失败: {e}"

                def load_translator_code(file_path):
                    """加载翻译服务代码"""
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            code = f.read()
                        return code
                    except Exception as e:
                        logger.error(f"加载代码失败: {e}")
                        return f"# 加载失败: {e}"

                def save_translator_code(file_path, code):
                    """保存翻译服务代码"""
                    try:
                        with open(file_path, 'w', encoding='utf-8') as f:
                            f.write(code)
                        return f"✅ 代码已保存到 {file_path}，请重启应用生效"
                    except Exception as e:
                        logger.error(f"保存代码失败: {e}")
                        return f"❌ 保存失败: {e}"

                save_translation_config_btn.click(
                    fn=save_translation_config,
                    inputs=[
                        default_trans_model, enable_translation, enable_review_translation,
                        enable_comparison_translation, enable_benchmark_translation,
                        translation_strategy, batch_translate_size
                    ],
                    outputs=[translation_config_status]
                )

                load_translator_code_btn.click(
                    fn=load_translator_code,
                    inputs=[translator_file_selector],
                    outputs=[translator_code_editor]
                )

                translator_file_selector.change(
                    fn=load_translator_code,
                    inputs=[translator_file_selector],
                    outputs=[translator_code_editor]
                )

                save_translator_code_btn.click(
                    fn=save_translator_code,
                    inputs=[translator_file_selector, translator_code_editor],
                    outputs=[translator_code_status]
                )

            # Tab 3: SystemPrompt配置
            with gr.Tab("SystemPrompt配置"):
                gr.Markdown("### Prompt模板编辑")

                # Prompt模板选择
                prompt_templates = ["translation.jinja", "ai_evaluation.jinja", "system_prompt.jinja"]
                selected_template = gr.Dropdown(
                    label="选择模板",
                    choices=prompt_templates,
                    value="translation.jinja"
                )

                prompt_editor = gr.Textbox(
                    label="模板内容",
                    lines=20,
                    placeholder="加载模板内容..."
                )

                load_prompt_btn = gr.Button("加载模板")
                save_prompt_btn = gr.Button("保存模板", variant="primary")
                prompt_status = gr.Textbox(label="状态", lines=2)

                def load_prompt_template(template_name):
                    """加载Prompt模板"""
                    try:
                        template_path = Path("config/prompts") / template_name
                        with open(template_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        return content
                    except Exception as e:
                        logger.error(f"加载模板失败: {e}")
                        return f"加载失败: {e}"

                def save_prompt_template(template_name, content):
                    """保存Prompt模板"""
                    try:
                        template_path = Path("config/prompts") / template_name
                        with open(template_path, 'w', encoding='utf-8') as f:
                            f.write(content)
                        return f"✅ 模板 {template_name} 保存成功！"
                    except Exception as e:
                        logger.error(f"保存模板失败: {e}")
                        return f"❌ 保存失败: {e}"

                # 选择模板时自动加载
                selected_template.change(
                    fn=load_prompt_template,
                    inputs=[selected_template],
                    outputs=[prompt_editor]
                )

                load_prompt_btn.click(
                    fn=load_prompt_template,
                    inputs=[selected_template],
                    outputs=[prompt_editor]
                )

                save_prompt_btn.click(
                    fn=save_prompt_template,
                    inputs=[selected_template, prompt_editor],
                    outputs=[prompt_status]
                )

            # Tab 4: 模型注册
            with gr.Tab("模型注册"):
                gr.Markdown("### 注册自定义对话模型")
                gr.Markdown("支持注册基于Qwen3或其他basemodel的本地模型")

                with gr.Row():
                    with gr.Column():
                        model_id_input = gr.Textbox(
                            label="模型ID",
                            placeholder="例如: qwen3-custom-v1",
                            info="用于系统内部识别的唯一ID"
                        )
                        model_name_input = gr.Textbox(
                            label="模型名称",
                            placeholder="例如: Qwen/Qwen2.5-7B-Instruct",
                            info="实际调用的模型名称"
                        )
                        model_display_name = gr.Textbox(
                            label="显示名称",
                            placeholder="例如: Qwen3 客服模型 v1",
                            info="在界面上显示的友好名称"
                        )

                    with gr.Column():
                        base_url_input = gr.Textbox(
                            label="Base URL",
                            placeholder="例如: http://localhost:8001/v1",
                            info="模型服务的API地址"
                        )
                        api_key_input = gr.Textbox(
                            label="API Key (可选)",
                            placeholder="留空或输入API密钥",
                            type="password"
                        )
                        temperature_input = gr.Slider(
                            minimum=0.0,
                            maximum=2.0,
                            step=0.1,
                            value=0.7,
                            label="Temperature"
                        )
                        max_tokens_input = gr.Slider(
                            minimum=512,
                            maximum=8192,
                            step=512,
                            value=4096,
                            label="Max Tokens"
                        )

                register_model_btn = gr.Button("注册模型", variant="primary")
                register_status = gr.Textbox(label="状态", lines=2)

                gr.Markdown("---\n### 已注册的对话模型")
                registered_models_display = gr.Markdown("")

                refresh_models_list_btn = gr.Button("刷新列表")

                def refresh_models_list():
                    """显示已注册的对话模型"""
                    try:
                        models_cfg = config.load_yaml('models.yaml')
                        dialog_models = models_cfg.get('dialog_models', [])

                        if not dialog_models:
                            return "暂无已注册的对话模型"

                        md = "| 模型ID | 显示名称 | Base URL | 模型名称 |\n"
                        md += "|--------|----------|----------|----------|\n"
                        for m in dialog_models:
                            provider_cfg = models_cfg['providers'].get(m['provider'], {})
                            base_url = provider_cfg.get('base_url', 'N/A')
                            md += f"| {m['id']} | {m['name']} | {base_url} | {m['model_name']} |\n"

                        return md
                    except Exception as e:
                        logger.error(f"刷新模型列表失败: {e}")
                        return f"刷新失败: {e}"

                def register_custom_model(model_id, model_name, display_name, base_url, api_key, temp, max_tok):
                    """注册自定义模型"""
                    try:
                        # 验证输入
                        if not model_id or not model_name or not display_name or not base_url:
                            return "❌ 请填写所有必填字段", refresh_models_list()

                        # 读取当前配置
                        models_config_path = Path("config/models.yaml")
                        with open(models_config_path, 'r', encoding='utf-8') as f:
                            models_cfg = yaml.safe_load(f)

                        # 检查模型ID是否已存在
                        dialog_models = models_cfg.get('dialog_models', [])
                        if any(m['id'] == model_id for m in dialog_models):
                            return f"❌ 模型ID '{model_id}' 已存在", refresh_models_list()

                        # 创建provider（使用model_id作为provider名称）
                        provider_id = f"custom_{model_id}"
                        if 'providers' not in models_cfg:
                            models_cfg['providers'] = {}

                        models_cfg['providers'][provider_id] = {
                            'api_key': api_key if api_key else 'EMPTY',
                            'base_url': base_url,
                            'timeout': 120
                        }

                        # 添加到dialog_models
                        new_model = {
                            'id': model_id,
                            'name': display_name,
                            'provider': provider_id,
                            'model_name': model_name,
                            'temperature': float(temp),
                            'max_tokens': int(max_tok)
                        }

                        if 'dialog_models' not in models_cfg:
                            models_cfg['dialog_models'] = []

                        models_cfg['dialog_models'].append(new_model)

                        # 保存配置
                        with open(models_config_path, 'w', encoding='utf-8') as f:
                            yaml.dump(models_cfg, f, allow_unicode=True, default_flow_style=False)

                        # 清除缓存
                        config.clear_cache()

                        return f"✅ 模型 '{display_name}' 注册成功！请重启应用生效", refresh_models_list()

                    except Exception as e:
                        logger.error(f"注册模型失败: {e}")
                        return f"❌ 注册失败: {e}", refresh_models_list()

                register_model_btn.click(
                    fn=register_custom_model,
                    inputs=[
                        model_id_input, model_name_input, model_display_name,
                        base_url_input, api_key_input, temperature_input, max_tokens_input
                    ],
                    outputs=[register_status, registered_models_display]
                )

                refresh_models_list_btn.click(
                    fn=refresh_models_list,
                    outputs=[registered_models_display]
                )

                # 页面加载时显示模型列表
                registered_models_display.value = refresh_models_list()

            # Tab 5: 高级配置
            with gr.Tab("高级配置"):
                gr.Markdown("### 当前模型配置（高级用户）")
                gr.Markdown("⚠️ 直接编辑YAML配置文件，请谨慎操作")

                # 读取模型配置
                models_config_path = Path("config/models.yaml")
                with open(models_config_path, 'r', encoding='utf-8') as f:
                    models_cfg = yaml.safe_load(f)

                gr.Markdown(f"**翻译模型**: {models_cfg['translation_models']['default']}")
                gr.Markdown(f"**评估模型**: {models_cfg['evaluation_models']['default']}")

                models_editor = gr.Textbox(
                    label="模型配置 (YAML)",
                    value=yaml.dump(models_cfg, allow_unicode=True, default_flow_style=False),
                    lines=20
                )

                save_models_btn = gr.Button("保存模型配置", variant="primary")
                models_status = gr.Textbox(label="状态", lines=2)

                def save_models_config(yaml_content):
                    """保存模型配置"""
                    try:
                        # 解析YAML
                        new_cfg = yaml.safe_load(yaml_content)

                        # 写回文件
                        with open(models_config_path, 'w', encoding='utf-8') as f:
                            yaml.dump(new_cfg, f, allow_unicode=True, default_flow_style=False)

                        # 清除缓存
                        config.clear_cache()

                        return "✅ 模型配置保存成功！需要重启应用生效"
                    except Exception as e:
                        logger.error(f"保存模型配置失败: {e}")
                        return f"❌ 保存失败: {e}"

                save_models_btn.click(
                    fn=save_models_config,
                    inputs=[models_editor],
                    outputs=[models_status]
                )

    return selected_template, prompt_editor
