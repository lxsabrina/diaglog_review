"""
数据导入Tab
"""
import gradio as gr
import logging
from src.data_manager import data_manager

logger = logging.getLogger(__name__)


def create_import_tab():
    """创建数据导入Tab"""

    with gr.Tab("数据导入"):
        gr.Markdown("## Excel数据导入")
        gr.Markdown("上传包含对话数据的Excel文件，支持sheet选择和字段映射")

        # Step 1: 文件上传
        with gr.Row():
            file_input = gr.File(
                label="Step 1: 选择Excel文件",
                file_types=['.xlsx', '.xls']
            )

        # Step 2: Sheet选择
        with gr.Row():
            sheet_dropdown = gr.Dropdown(
                label="Step 2: 选择Sheet",
                choices=[],
                interactive=True
            )
            load_sheet_btn = gr.Button("加载Sheet信息", size="sm")

        # Step 3: 字段映射
        gr.Markdown("### Step 3: 字段映射")
        gr.Markdown("将Excel中的列名映射到系统字段（必需字段需要映射，可选字段可留空）")

        with gr.Row():
            with gr.Column():
                gr.Markdown("**必需字段**")
                dataset_id_mapping = gr.Dropdown(label="dataset_id (数据集ID)", choices=[], allow_custom_value=True)
                conversation_id_mapping = gr.Dropdown(label="conversation_id (对话ID)", choices=[], allow_custom_value=True)
                turn_index_mapping = gr.Dropdown(label="turn_index (轮次序号)", choices=[], allow_custom_value=True)
                role_mapping = gr.Dropdown(label="role (角色)", choices=[], allow_custom_value=True)
                content_ja_mapping = gr.Dropdown(label="content_ja (日语原文)", choices=[], allow_custom_value=True)

            with gr.Column():
                gr.Markdown("**可选字段**")
                dataset_name_mapping = gr.Dropdown(label="dataset_name (数据集名称)", choices=[], allow_custom_value=True)
                content_en_mapping = gr.Dropdown(label="content_en (英文翻译)", choices=[], allow_custom_value=True)
                model_name_mapping = gr.Dropdown(label="model_name (模型名称)", choices=[], allow_custom_value=True)
                first_token_latency_mapping = gr.Dropdown(label="first_token_latency_ms (首token延迟)", choices=[], allow_custom_value=True)
                total_latency_mapping = gr.Dropdown(label="total_latency_ms (总延迟)", choices=[], allow_custom_value=True)
                token_count_mapping = gr.Dropdown(label="token_count (token数)", choices=[], allow_custom_value=True)

        auto_match_btn = gr.Button("自动匹配字段", variant="secondary")

        # Step 4: 导入
        import_btn = gr.Button("Step 4: 开始导入", variant="primary", size="lg")
        import_status = gr.Textbox(label="导入状态", lines=8)

        # 状态变量
        current_file_path = gr.State(None)
        excel_columns = gr.State([])

        def load_sheets(file):
            """加载Excel的sheet列表"""
            if file is None:
                return gr.Dropdown(choices=[]), None, []

            try:
                sheets = data_manager.get_excel_sheets(file.name)
                if sheets:
                    return gr.Dropdown(choices=sheets, value=sheets[0]), file.name, []
                else:
                    return gr.Dropdown(choices=[]), file.name, []
            except Exception as e:
                logger.error(f"加载sheet失败: {e}")
                return gr.Dropdown(choices=[]), None, []

        def load_columns(file_path, sheet_name):
            """加载Excel的列名"""
            if not file_path or not sheet_name:
                return [gr.Dropdown(choices=[]) for _ in range(11)] + [[]]

            try:
                columns = data_manager.get_excel_columns(file_path, sheet_name)
                choices_with_empty = [""] + columns  # 添加空选项

                # 返回更新后的dropdown和列名列表
                return [gr.Dropdown(choices=choices_with_empty) for _ in range(11)] + [columns]

            except Exception as e:
                logger.error(f"加载列名失败: {e}")
                return [gr.Dropdown(choices=[]) for _ in range(11)] + [[]]

        def auto_match_fields(columns):
            """自动匹配字段"""
            if not columns:
                return ["" for _ in range(11)]

            # 系统字段名
            system_fields = [
                'dataset_id', 'conversation_id', 'turn_index', 'role', 'content_ja',
                'dataset_name', 'content_en', 'model_name',
                'first_token_latency_ms', 'total_latency_ms', 'token_count'
            ]

            matched = []
            for field in system_fields:
                # 尝试精确匹配
                if field in columns:
                    matched.append(field)
                    continue

                # 尝试模糊匹配
                field_lower = field.lower()
                found = False
                for col in columns:
                    col_lower = col.lower()
                    if field_lower in col_lower or col_lower in field_lower:
                        matched.append(col)
                        found = True
                        break

                if not found:
                    matched.append("")

            return matched

        # 事件绑定
        file_input.change(
            fn=load_sheets,
            inputs=[file_input],
            outputs=[sheet_dropdown, current_file_path, excel_columns]
        )

        load_sheet_btn.click(
            fn=load_columns,
            inputs=[current_file_path, sheet_dropdown],
            outputs=[
                dataset_id_mapping, conversation_id_mapping, turn_index_mapping,
                role_mapping, content_ja_mapping, dataset_name_mapping,
                content_en_mapping, model_name_mapping, first_token_latency_mapping,
                total_latency_mapping, token_count_mapping, excel_columns
            ]
        )

        auto_match_btn.click(
            fn=auto_match_fields,
            inputs=[excel_columns],
            outputs=[
                dataset_id_mapping, conversation_id_mapping, turn_index_mapping,
                role_mapping, content_ja_mapping, dataset_name_mapping,
                content_en_mapping, model_name_mapping, first_token_latency_mapping,
                total_latency_mapping, token_count_mapping
            ]
        )

        def handle_import(
            file_path, sheet_name,
            dataset_id_col, conversation_id_col, turn_index_col, role_col, content_ja_col,
            dataset_name_col, content_en_col, model_name_col,
            first_token_col, total_latency_col, token_count_col
        ):
            """处理文件导入"""
            if not file_path:
                return "请先选择文件"

            if not sheet_name:
                return "请选择Sheet"

            # 验证必需字段
            if not all([dataset_id_col, conversation_id_col, turn_index_col, role_col, content_ja_col]):
                return "请至少映射所有必需字段（dataset_id, conversation_id, turn_index, role, content_ja）"

            try:
                # 构建字段映射
                field_mapping = {}
                mappings = [
                    ('dataset_id', dataset_id_col),
                    ('conversation_id', conversation_id_col),
                    ('turn_index', turn_index_col),
                    ('role', role_col),
                    ('content_ja', content_ja_col),
                    ('dataset_name', dataset_name_col),
                    ('content_en', content_en_col),
                    ('model_name', model_name_col),
                    ('first_token_latency_ms', first_token_col),
                    ('total_latency_ms', total_latency_col),
                    ('token_count', token_count_col)
                ]

                for sys_field, excel_col in mappings:
                    if excel_col and excel_col.strip():
                        field_mapping[sys_field] = excel_col

                # 调用导入
                success, message, stats = data_manager.import_from_excel(
                    file_path=file_path,
                    sheet_name=sheet_name,
                    field_mapping=field_mapping
                )

                if success:
                    result = f"✅ {message}\n\n"
                    result += f"统计信息:\n"
                    result += f"- Sheet: {sheet_name}\n"
                    result += f"- 总行数: {stats.get('total_rows', 0)}\n"
                    result += f"- 数据集数: {stats.get('datasets', 0)}\n"
                    result += f"- 对话数: {stats.get('conversations', 0)}\n"
                    result += f"- 成功: {stats.get('success_count', 0)}\n"
                    result += f"- 失败: {stats.get('error_count', 0)}\n"
                    return result
                else:
                    return f"❌ {message}"

            except Exception as e:
                logger.error(f"导入处理失败: {e}")
                return f"❌ 导入失败: {str(e)}"

        import_btn.click(
            fn=handle_import,
            inputs=[
                current_file_path, sheet_dropdown,
                dataset_id_mapping, conversation_id_mapping, turn_index_mapping,
                role_mapping, content_ja_mapping, dataset_name_mapping,
                content_en_mapping, model_name_mapping, first_token_latency_mapping,
                total_latency_mapping, token_count_mapping
            ],
            outputs=[import_status]
        )

    return file_input, import_btn, import_status
