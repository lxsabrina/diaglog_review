"""
对话评审Tab（对比模式）
左右对比Old vs New模型，选择哪个better
"""
import gradio as gr
import logging
from src.database_function import (
    get_all_datasets, get_conversations_by_dataset,
    get_conversation_turns, get_conversation_summary,
    save_manual_evaluation
)
from src.config_loader import config

logger = logging.getLogger(__name__)


def create_review_tab_v2():
    """创建对话评审Tab（对比模式）"""

    with gr.Tab("模型对比评审"):
        gr.Markdown("## 模型对比与Better标注")
        gr.Markdown("左侧导航，中间左右对比Old vs New模型，右侧选择哪个更好（用于强化学习）")

        with gr.Row():
            # 左侧：导航（scale=1）
            with gr.Column(scale=1):
                gr.Markdown("### 导航")
                dataset_dropdown = gr.Dropdown(
                    label="数据集",
                    choices=[],
                    interactive=True
                )
                refresh_datasets_btn = gr.Button("刷新", size="sm")

                conversation_list = gr.Dropdown(
                    label="对话列表",
                    choices=[],
                    interactive=True
                )
                conversation_info = gr.Textbox(
                    label="对话信息",
                    lines=2,
                    interactive=False
                )

                gr.Markdown("---\n### 对比配置")

                # 获取可用的dialog模型列表
                models_config = config.load_yaml('models.yaml')
                dialog_models = [(m['name'], m['id']) for m in models_config.get('dialog_models', [])]

                new_model_selector = gr.Dropdown(
                    label="New模型",
                    choices=dialog_models,
                    value=dialog_models[0][1] if dialog_models else None,
                    info="选择新模型进行对比"
                )

                gr.Markdown("---")
                prev_btn = gr.Button("⬅️ 上一条", size="sm")
                next_btn = gr.Button("下一条 ➡️", size="sm")

            # 中间：左右对比（scale=3）
            with gr.Column(scale=3):
                with gr.Row():
                    # 左侧：Old模型
                    with gr.Column(scale=1):
                        gr.Markdown("### 📋 Old模型")
                        old_conversation_display = gr.Markdown(
                            "请选择对话",
                            elem_classes="scrollable-conversation",
                            height=700
                        )

                    # 右侧：New模型
                    with gr.Column(scale=1):
                        gr.Markdown("### ⚡ New模型")
                        new_conversation_display = gr.Markdown(
                            "*等待加载...*",
                            elem_classes="scrollable-conversation",
                            height=700
                        )

            # 右侧：Better标注（scale=1）
            with gr.Column(scale=1):
                gr.Markdown("### Better标注")
                gr.Markdown("选择哪个模型的回复更好（用于强化学习训练）")

                better_choice = gr.Radio(
                    choices=["Old模型更好", "New模型更好", "两者相当", "两者都不好"],
                    value="两者相当",
                    label="Better选择",
                    info="选择你认为更好的回复"
                )

                gr.Markdown("---\n### 附加标注（可选）")

                quality_diff = gr.Radio(
                    choices=["显著更好", "稍好一些", "差不多", "稍差一些", "显著更差"],
                    value="差不多",
                    label="质量差异",
                    info="Old相比New的质量差异"
                )

                notes = gr.Textbox(
                    label="标注备注",
                    lines=4,
                    placeholder="可选：描述为什么一个比另一个更好..."
                )

                save_btn = gr.Button("💾 保存Better标注", variant="primary")
                save_status = gr.Textbox(label="状态", lines=2)

                gr.Markdown("---\n### 统计信息")
                comparison_stats = gr.Markdown("*选择对话后显示统计*")

        # 状态变量
        current_conv_id = gr.State("")
        current_dataset_id = gr.State("")
        conversation_ids_state = gr.State([])
        current_index = gr.State(0)
        current_turns = gr.State([])  # 保存Old模型对话
        new_responses = gr.State([])  # 保存New模型推理结果

        # 事件处理函数
        def refresh_datasets():
            """刷新数据集列表"""
            datasets = get_all_datasets()
            choices = [(f"{ds['name']} ({ds['dataset_id']})", ds['dataset_id']) for ds in datasets]
            return gr.Dropdown(choices=choices)

        def load_conversations(dataset_id):
            """加载对话列表"""
            if not dataset_id:
                return gr.Dropdown(choices=[]), "", dataset_id, [], 0

            conv_ids = get_conversations_by_dataset(dataset_id)
            choices = []
            for conv_id in conv_ids:
                summary = get_conversation_summary(conv_id)
                label = f"{conv_id} ({summary.get('turn_count', 0)}轮)"
                choices.append((label, conv_id))

            return gr.Dropdown(choices=choices), "", dataset_id, conv_ids, 0

        def load_and_compare(conv_id, model_id):
            """加载对话并自动推理对比"""
            if not conv_id or not model_id:
                return (
                    "请选择对话和模型", "*请先选择对话和模型*",
                    "", conv_id, [], [], "*选择对话后显示*"
                )

            try:
                turns = get_conversation_turns(conv_id)
                if not turns:
                    return (
                        "对话数据为空", "*对话数据为空*",
                        "", conv_id, [], [], "*数据为空*"
                    )

                # 构建Old模型显示
                old_md = f"# Old模型: {conv_id}\n\n"
                for turn in turns:
                    role_emoji = "👤" if turn['role'] == 'user' else "🤖"
                    role_text = "User" if turn['role'] == 'user' else f"Assistant [{turn.get('model_name', 'unknown')}]"

                    old_md += f"### {role_emoji} {role_text} (Turn {turn['turn_index']})\n\n"
                    old_md += f"{turn.get('content_en', turn['content_ja'])}\n\n"
                    old_md += "---\n\n"

                # 自动推理New模型
                logger.info(f"开始推理New模型: {model_id}")
                new_md, new_resps = infer_new_model_internal(turns, model_id)

                # 生成统计信息
                info = f"共 {len(turns)} 轮对话"
                stats_md = f"**对话ID:** {conv_id}\n\n**轮次数:** {len(turns)}\n\n**New模型:** {model_id}"

                return old_md, new_md, info, conv_id, turns, new_resps, stats_md

            except Exception as e:
                logger.error(f"加载对话失败: {e}")
                return (
                    f"**错误:** {str(e)}", f"**错误:** {str(e)}",
                    "", conv_id, [], [], f"**错误:** {str(e)}"
                )

        def infer_new_model_internal(turns, model_id):
            """使用新模型推理（内部函数）"""
            try:
                from openai import OpenAI
                from src.claude_adapter import ClaudeClient

                model_cfg = config.get_model_config(model_id, 'dialog')
                provider_cfg = model_cfg['provider_config']

                # 初始化客户端
                if model_cfg['provider'] == 'claude':
                    client = ClaudeClient(
                        api_key=provider_cfg['api_key'],
                        base_url=provider_cfg.get('base_url'),
                        timeout=provider_cfg.get('timeout', 120)
                    )
                else:
                    client = OpenAI(
                        api_key=provider_cfg['api_key'],
                        base_url=provider_cfg.get('base_url')
                    )

                # 构建对话历史并推理
                messages = []
                new_responses = []

                md = f"# New模型: {model_id}\n\n"

                for turn in turns:
                    if turn['role'] == 'user':
                        user_content = turn.get('content_en', turn['content_ja'])
                        messages.append({"role": "user", "content": user_content})

                        md += f"### 👤 User (Turn {turn['turn_index']})\n\n"
                        md += f"{user_content}\n\n"
                        md += "---\n\n"

                    else:
                        # 模型回复 - 实时推理
                        md += f"### 🤖 New Assistant (Turn {turn['turn_index']})\n\n"

                        try:
                            response = client.chat.completions.create(
                                model=model_cfg['model_name'],
                                messages=messages,
                                temperature=model_cfg.get('temperature', 0.7),
                                max_tokens=model_cfg.get('max_tokens', 4096)
                            )

                            new_response = response.choices[0].message.content
                            messages.append({"role": "assistant", "content": new_response})
                            new_responses.append(new_response)

                            md += f"{new_response}\n\n"

                        except Exception as e:
                            logger.error(f"推理失败: {e}")
                            md += f"**推理失败:** {str(e)}\n\n"
                            new_responses.append(f"[ERROR: {str(e)}]")

                        md += "---\n\n"

                logger.info(f"New模型推理完成: {len(new_responses)} 条回复")
                return md, new_responses

            except Exception as e:
                logger.error(f"推理失败: {e}")
                return f"**推理失败:** {str(e)}", []

        def save_better_annotation(conv_id, better, quality_diff_val, notes_text, old_turns, new_resps):
            """保存Better标注"""
            if not conv_id:
                return "请先选择对话"

            # 将better选择转换为数据库字段
            better_map = {
                "Old模型更好": "old",
                "New模型更好": "new",
                "两者相当": "tie",
                "两者都不好": "both_bad"
            }

            # 保存到数据库（扩展manual_evaluations表）
            # 这里需要修改database_function.py来支持better字段
            try:
                from src.database_function import save_better_annotation as save_better_db

                success = save_better_db(
                    conversation_id=conv_id,
                    better_choice=better_map.get(better, "tie"),
                    quality_difference=quality_diff_val,
                    notes=notes_text,
                    old_responses=[t.get('content_en', t['content_ja']) for t in old_turns if t['role'] == 'assistant'],
                    new_responses=new_resps
                )

                if success:
                    return "✅ Better标注保存成功"
                else:
                    return "❌ 保存失败"

            except ImportError:
                # 如果save_better_annotation还未实现，使用原有的save_manual_evaluation
                logger.warning("save_better_annotation未实现，使用临时方案")

                # 临时方案：将better信息保存到notes字段
                better_info = f"[BETTER: {better_map.get(better, 'tie')}] [DIFF: {quality_diff_val}] {notes_text}"

                success = save_manual_evaluation(
                    conversation_id=conv_id,
                    evaluator_name="default_user",
                    quality_score=3,  # 默认值
                    is_correct=True,  # 默认值
                    issue_category="no_issue",  # 默认值
                    notes=better_info
                )

                if success:
                    return "✅ Better标注保存成功（临时方案）"
                else:
                    return "❌ 保存失败"

        def navigate(conv_ids, current_idx, direction, model_id):
            """导航到上一条/下一条"""
            if not conv_ids:
                return "", "*请先选择数据集*", "", 0, [], [], "*选择对话后显示*"

            if direction == "prev":
                new_idx = max(0, current_idx - 1)
            else:  # next
                new_idx = min(len(conv_ids) - 1, current_idx + 1)

            conv_id = conv_ids[new_idx]
            old_md, new_md, info, _, turns, new_resps, stats_md = load_and_compare(conv_id, model_id)
            return old_md, new_md, info, new_idx, turns, new_resps, stats_md

        # 绑定事件
        refresh_datasets_btn.click(
            fn=refresh_datasets,
            outputs=[dataset_dropdown]
        )

        dataset_dropdown.change(
            fn=load_conversations,
            inputs=[dataset_dropdown],
            outputs=[conversation_list, conversation_info, current_dataset_id, conversation_ids_state, current_index]
        )

        conversation_list.change(
            fn=load_and_compare,
            inputs=[conversation_list, new_model_selector],
            outputs=[
                old_conversation_display, new_conversation_display, conversation_info,
                current_conv_id, current_turns, new_responses, comparison_stats
            ]
        )

        # 切换模型时重新推理
        new_model_selector.change(
            fn=load_and_compare,
            inputs=[current_conv_id, new_model_selector],
            outputs=[
                old_conversation_display, new_conversation_display, conversation_info,
                current_conv_id, current_turns, new_responses, comparison_stats
            ]
        )

        prev_btn.click(
            fn=lambda ids, idx, model: navigate(ids, idx, "prev", model),
            inputs=[conversation_ids_state, current_index, new_model_selector],
            outputs=[
                old_conversation_display, new_conversation_display, conversation_info,
                current_index, current_turns, new_responses, comparison_stats
            ]
        )

        next_btn.click(
            fn=lambda ids, idx, model: navigate(ids, idx, "next", model),
            inputs=[conversation_ids_state, current_index, new_model_selector],
            outputs=[
                old_conversation_display, new_conversation_display, conversation_info,
                current_index, current_turns, new_responses, comparison_stats
            ]
        )

        save_btn.click(
            fn=save_better_annotation,
            inputs=[current_conv_id, better_choice, quality_diff, notes, current_turns, new_responses],
            outputs=[save_status]
        )

    return dataset_dropdown, refresh_datasets_btn
