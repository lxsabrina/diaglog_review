"""
对话评审Tab
"""
import gradio as gr
import logging
from src.database_function import (
    get_all_datasets, get_conversations_by_dataset,
    get_conversation_turns, get_conversation_summary,
    save_manual_evaluation,
    update_translation
)
from src.config_loader import config
from src.translator import get_translator

logger = logging.getLogger(__name__)


def create_review_tab():
    """创建对话评审Tab"""

    with gr.Tab("对话评审"):
        gr.Markdown("## 对话评审与标注")

        with gr.Row():
            # 左侧：数据集和对话选择（scale=1，较窄）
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
                    lines=3,
                    interactive=False
                )

                # 导航按钮
                gr.Markdown("---")
                prev_btn = gr.Button("⬅️ 上一条", size="sm")
                next_btn = gr.Button("下一条 ➡️", size="sm")

            # 中间：对话详情（scale=3，较宽）
            with gr.Column(scale=3):
                gr.Markdown("### 对话内容")
                conversation_display = gr.Markdown(
                    "请选择对话",
                    elem_classes="scrollable-conversation",
                    height=700
                )

                # 操作按钮（只保留翻译）
                with gr.Row():
                    translate_btn = gr.Button("🌐 翻译", size="sm")

            # 右侧：人工标注面板（scale=2，中等宽度）
            with gr.Column(scale=2):
                gr.Markdown("### 人工标注")

                quality_score = gr.Radio(
                    choices=["1", "2", "3", "4", "5"],
                    value="3",
                    label="质量评分",
                    info="1=很差，5=很好"
                )

                is_correct = gr.Radio(
                    choices=["是", "否"],
                    value="是",
                    label="回答准确性"
                )

                issue_categories = config.get_issue_categories()
                category_choices = [(cat['name'], cat['id']) for cat in issue_categories]

                issue_category = gr.Dropdown(
                    label="问题分类",
                    choices=category_choices,
                    value="no_issue"
                )

                notes = gr.Textbox(
                    label="标注备注",
                    lines=4,
                    placeholder="输入评审备注..."
                )

                save_btn = gr.Button("💾 保存标注", variant="primary")
                save_status = gr.Textbox(label="保存状态", lines=2)

        # 状态变量
        current_conv_id = gr.State("")
        current_dataset_id = gr.State("")
        conversation_ids_state = gr.State([])
        current_index = gr.State(0)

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
                if summary.get('quality_score'):
                    label += f" ⭐{summary['quality_score']}"
                choices.append((label, conv_id))

            return gr.Dropdown(choices=choices), "", dataset_id, conv_ids, 0

        def display_conversation(conv_id):
            """显示对话内容"""
            if not conv_id:
                return "请选择对话", "", conv_id, ""

            turns = get_conversation_turns(conv_id)
            if not turns:
                return "对话数据为空", "", conv_id, ""

            # 构建对话显示
            md = f"# 对话: {conv_id}\n\n"
            for turn in turns:
                role_emoji = "👤" if turn['role'] == 'user' else "🤖"
                role_text = "User" if turn['role'] == 'user' else f"Assistant [{turn.get('model_name', 'unknown')}]"

                md += f"### {role_emoji} {role_text} (Turn {turn['turn_index']})\n\n"
                md += f"**原文:** {turn['content_ja']}\n\n"

                if turn.get('content_en'):
                    md += f"**翻译:** {turn['content_en']}\n\n"
                else:
                    md += f"**翻译:** *未翻译*\n\n"

                md += "---\n\n"

            info = f"共 {len(turns)} 轮对话"
            summary = get_conversation_summary(conv_id)
            if summary.get('quality_score'):
                info += f" | 质量分: {summary['quality_score']}"

            return md, info, conv_id, ""

        def translate_conversation(conv_id):
            """翻译当前对话"""
            if not conv_id:
                return "请先选择对话", "", "请先选择对话"

            turns = get_conversation_turns(conv_id)
            translator = get_translator()

            translated_count = 0
            for turn in turns:
                if not turn.get('content_en') or turn['content_en'].strip() == '':
                    translation = translator.translate(turn['content_ja'])
                    if translation:
                        update_translation(conv_id, turn['turn_index'], translation)
                        translated_count += 1

            # 重新显示
            md, info, _, _ = display_conversation(conv_id)
            return md, info, f"✅ 翻译完成: {translated_count} 条"

        def save_evaluation(conv_id, quality, is_correct_val, issue_cat, note_text):
            """保存人工标注"""
            if not conv_id:
                return "请先选择对话"

            is_correct_bool = (is_correct_val == "是")

            success = save_manual_evaluation(
                conversation_id=conv_id,
                evaluator_name="default_user",
                quality_score=int(quality),
                is_correct=is_correct_bool,
                issue_category=issue_cat,
                notes=note_text
            )

            if success:
                return "✅ 保存成功"
            else:
                return "❌ 保存失败"

        def navigate(conv_ids, current_idx, direction):
            """导航到上一条/下一条"""
            if not conv_ids:
                return "", "", 0, ""

            if direction == "prev":
                new_idx = max(0, current_idx - 1)
            else:  # next
                new_idx = min(len(conv_ids) - 1, current_idx + 1)

            conv_id = conv_ids[new_idx]
            md, info, _, _ = display_conversation(conv_id)
            return md, info, new_idx, ""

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
            fn=display_conversation,
            inputs=[conversation_list],
            outputs=[conversation_display, conversation_info, current_conv_id, save_status]
        )

        translate_btn.click(
            fn=translate_conversation,
            inputs=[current_conv_id],
            outputs=[conversation_display, conversation_info, save_status]
        )

        prev_btn.click(
            fn=lambda ids, idx: navigate(ids, idx, "prev"),
            inputs=[conversation_ids_state, current_index],
            outputs=[conversation_display, conversation_info, current_index, save_status]
        )

        next_btn.click(
            fn=lambda ids, idx: navigate(ids, idx, "next"),
            inputs=[conversation_ids_state, current_index],
            outputs=[conversation_display, conversation_info, current_index, save_status]
        )

        save_btn.click(
            fn=save_evaluation,
            inputs=[current_conv_id, quality_score, is_correct, issue_category, notes],
            outputs=[save_status]
        )

    return dataset_dropdown, refresh_datasets_btn
