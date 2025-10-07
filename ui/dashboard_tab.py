"""
统计看板Tab
"""
import gradio as gr
import logging
from src.database_function import get_all_datasets, get_dataset_statistics
from src.metrics_calculator import metrics_calculator

logger = logging.getLogger(__name__)


def create_dashboard_tab():
    """创建统计看板Tab"""

    with gr.Tab("统计看板"):
        gr.Markdown("## 数据集统计分析")

        with gr.Row():
            # 左侧：筛选条件（scale=1）
            with gr.Column(scale=1):
                gr.Markdown("### 筛选条件")

                dataset_selector = gr.Dropdown(
                    label="数据集",
                    choices=[],
                    interactive=True,
                    info="选择要查看的数据集"
                )
                refresh_dashboard_btn = gr.Button("刷新数据集", size="sm")

                gr.Markdown("---\n### 对比选项")

                # 多数据集对比
                enable_comparison = gr.Checkbox(
                    label="启用多数据集对比",
                    value=False,
                    info="同时显示多个数据集的统计"
                )

                comparison_datasets = gr.CheckboxGroup(
                    label="选择对比数据集",
                    choices=[],
                    visible=False,
                    info="最多选择3个数据集进行对比"
                )

                gr.Markdown("---\n### Benchmark筛选")

                benchmark_filter = gr.Dropdown(
                    label="Benchmark类型",
                    choices=[
                        ("全部", "all"),
                        ("客服对话", "customer_service"),
                        ("技术支持", "tech_support"),
                        ("闲聊", "chitchat"),
                        ("自定义", "custom")
                    ],
                    value="all",
                    info="筛选特定类型的对话"
                )

                gr.Markdown("---\n### 时间范围")

                time_range = gr.Radio(
                    choices=["最近7天", "最近30天", "全部时间"],
                    value="全部时间",
                    label="时间范围"
                )

                gr.Markdown("---")

                load_stats_btn = gr.Button("加载统计", variant="primary")

            # 右侧：核心指标完整展示（scale=3）
            with gr.Column(scale=3):
                gr.Markdown("### 核心指标")

                # 统计数据展示区域
                with gr.Tabs():
                    # Tab 1: 总览
                    with gr.Tab("总览"):
                        overview_display = gr.Markdown(
                            "*请选择数据集并加载统计*",
                            elem_classes="scrollable-conversation",
                            height=650
                        )

                    # Tab 2: 质量分析
                    with gr.Tab("质量分析"):
                        quality_analysis = gr.Markdown(
                            "*请选择数据集并加载统计*",
                            elem_classes="scrollable-conversation",
                            height=650
                        )

                    # Tab 3: 问题分布
                    with gr.Tab("问题分布"):
                        issue_distribution = gr.Markdown(
                            "*请选择数据集并加载统计*",
                            elem_classes="scrollable-conversation",
                            height=650
                        )

                    # Tab 4: 性能指标
                    with gr.Tab("性能指标"):
                        performance_metrics = gr.Markdown(
                            "*请选择数据集并加载统计*",
                            elem_classes="scrollable-conversation",
                            height=650
                        )

                    # Tab 5: Benchmark对比
                    with gr.Tab("Benchmark对比"):
                        benchmark_comparison = gr.Markdown(
                            "*请在左侧选择多个数据集进行对比*",
                            elem_classes="scrollable-conversation",
                            height=650
                        )

                # 导出按钮
                gr.Markdown("---")
                with gr.Row():
                    export_report_btn = gr.Button("📥 导出统计报告", size="sm")
                    export_status = gr.Textbox(label="导出状态", lines=1)

        # 事件处理函数
        def refresh_dashboard():
            """刷新数据集列表"""
            datasets = get_all_datasets()
            choices = [(f"{ds['name']} ({ds['dataset_id']})", ds['dataset_id']) for ds in datasets]
            return gr.Dropdown(choices=choices), gr.CheckboxGroup(choices=[c[1] for c in choices])

        def toggle_comparison(enable):
            """切换对比模式"""
            return gr.CheckboxGroup(visible=enable)

        def load_dashboard_data(dataset_id, enable_comp, comp_datasets, benchmark_type, time_range_val):
            """加载看板数据"""
            if not dataset_id:
                empty_msg = "*请选择数据集并加载统计*"
                return empty_msg, empty_msg, empty_msg, empty_msg, empty_msg

            # 获取基础统计
            stats = get_dataset_statistics(dataset_id)

            # 生成各个Tab的内容
            overview_md = generate_overview(dataset_id, stats)
            quality_md = generate_quality_analysis(dataset_id, stats)
            issue_md = generate_issue_distribution(dataset_id)
            perf_md = generate_performance_metrics(dataset_id)

            # 如果启用对比，生成对比视图
            if enable_comp and comp_datasets:
                comparison_md = generate_benchmark_comparison([dataset_id] + list(comp_datasets))
            else:
                comparison_md = "*请在左侧选择多个数据集进行对比*"

            return overview_md, quality_md, issue_md, perf_md, comparison_md

        def generate_overview(dataset_id, stats):
            """生成总览"""
            md = f"# 数据集总览: {dataset_id}\n\n"
            md += "## 基础统计\n\n"
            md += "| 指标 | 数值 |\n"
            md += "|------|------|\n"
            md += f"| 对话总数 | {stats.get('conversation_count', 0)} |\n"
            md += f"| 平均质量分 | {stats.get('avg_quality_score', 0):.2f}/5.0 |\n"
            md += f"| 准确率 | {stats.get('accuracy', 0):.1f}% |\n"
            md += f"| 问题总数 | {stats.get('issue_count', 0)} |\n"
            md += f"| 已标注对话数 | {stats.get('annotated_count', 0)} |\n\n"

            md += "## 质量分布\n\n"
            md += "| 质量分 | 对话数 | 占比 |\n"
            md += "|--------|--------|------|\n"
            # TODO: 添加质量分分布统计
            md += "| 5分 | - | - |\n"
            md += "| 4分 | - | - |\n"
            md += "| 3分 | - | - |\n"
            md += "| 2分 | - | - |\n"
            md += "| 1分 | - | - |\n\n"

            return md

        def generate_quality_analysis(dataset_id, stats):
            """生成质量分析"""
            md = f"# 质量分析: {dataset_id}\n\n"

            md += "## AI评估统计\n\n"
            md += "| 维度 | 平均分 | 最高分 | 最低分 |\n"
            md += "|------|--------|--------|--------|\n"
            md += "| 指令跟随 | - | - | - |\n"
            md += "| 事实准确 | - | - | - |\n"
            md += "| 流畅度 | - | - | - |\n"
            md += "| 有用性 | - | - | - |\n\n"

            md += f"**总体平均分:** {stats.get('avg_quality_score', 0):.2f}/5.0\n\n"

            md += "## 准确性统计\n\n"
            md += f"- 准确对话数: -\n"
            md += f"- 不准确对话数: -\n"
            md += f"- 准确率: {stats.get('accuracy', 0):.1f}%\n\n"

            return md

        def generate_issue_distribution(dataset_id):
            """生成问题分布"""
            md = f"# 问题分布: {dataset_id}\n\n"

            issue_dist = metrics_calculator.calculate_issue_distribution(dataset_id)

            if issue_dist:
                md += "| 问题类型 | 数量 | 占比 |\n"
                md += "|---------|------|------|\n"

                total_issues = sum(issue_dist.values())
                for category, count in issue_dist.items():
                    percentage = (count / total_issues * 100) if total_issues > 0 else 0
                    md += f"| {category} | {count} | {percentage:.1f}% |\n"

                md += f"\n**问题总数:** {total_issues}\n\n"

                # 问题严重程度分布
                md += "## 严重程度分布\n\n"
                md += "| 严重程度 | 数量 | 占比 |\n"
                md += "|----------|------|------|\n"
                md += "| 严重 (Critical) | - | - |\n"
                md += "| 中等 (Medium) | - | - |\n"
                md += "| 轻微 (Minor) | - | - |\n\n"
            else:
                md += "*暂无问题数据*\n"

            return md

        def generate_performance_metrics(dataset_id):
            """生成性能指标"""
            md = f"# 性能指标: {dataset_id}\n\n"

            latency = metrics_calculator.calculate_latency_stats(dataset_id)

            if latency.get('first_token'):
                ft = latency['first_token']
                ct = latency.get('continue_token', {})

                md += "## 首Token延迟 (ms)\n\n"
                md += "| 指标 | 数值 |\n"
                md += "|------|------|\n"
                md += f"| 平均 | {ft.get('mean', 'N/A')} |\n"
                md += f"| P50 | {ft.get('p50', 'N/A')} |\n"
                md += f"| P90 | {ft.get('p90', 'N/A')} |\n"
                md += f"| P95 | {ft.get('p95', 'N/A')} |\n"
                md += f"| P99 | {ft.get('p99', 'N/A')} |\n\n"

                md += "## 续Token延迟 (ms/token)\n\n"
                md += "| 指标 | 数值 |\n"
                md += "|------|------|\n"
                md += f"| 平均 | {ct.get('mean', 'N/A')} |\n"
                md += f"| P50 | {ct.get('p50', 'N/A')} |\n"
                md += f"| P90 | {ct.get('p90', 'N/A')} |\n"
                md += f"| P95 | {ct.get('p95', 'N/A')} |\n"
                md += f"| P99 | {ct.get('p99', 'N/A')} |\n\n"

                md += f"**样本数:** {latency.get('sample_count', 0)}\n\n"

                # Token统计
                md += "## Token统计\n\n"
                md += "| 指标 | 数值 |\n"
                md += "|------|------|\n"
                md += f"| 总Token数 | {latency.get('total_tokens', 0)} |\n"
                md += f"| 平均Token数/对话 | {latency.get('avg_tokens_per_conv', 0):.1f} |\n\n"
            else:
                md += "*暂无性能数据*\n"

            return md

        def generate_benchmark_comparison(dataset_ids):
            """生成Benchmark对比"""
            if not dataset_ids or len(dataset_ids) < 2:
                return "*请选择至少2个数据集进行对比*"

            md = "# Benchmark对比\n\n"
            md += f"**对比数据集:** {', '.join(dataset_ids)}\n\n"

            md += "## 核心指标对比\n\n"
            md += "| 指标 | " + " | ".join(dataset_ids) + " |\n"
            md += "|------|" + "|".join(["------" for _ in dataset_ids]) + "|\n"

            # 获取各数据集统计
            all_stats = [get_dataset_statistics(ds_id) for ds_id in dataset_ids]

            metrics_list = [
                ("对话数", "conversation_count", ""),
                ("平均质量分", "avg_quality_score", "/5.0"),
                ("准确率", "accuracy", "%"),
                ("问题数", "issue_count", "")
            ]

            for metric_name, key, unit in metrics_list:
                row = f"| {metric_name} | "
                for stats in all_stats:
                    value = stats.get(key, 0)
                    if isinstance(value, float):
                        row += f"{value:.2f}{unit} | "
                    else:
                        row += f"{value}{unit} | "
                md += row + "\n"

            md += "\n## 性能对比\n\n"
            md += "*TODO: 添加性能对比图表*\n\n"

            return md

        def export_report(dataset_id):
            """导出统计报告"""
            if not dataset_id:
                return "请先选择数据集"

            try:
                from src.data_manager import data_manager
                success, message = data_manager.export_to_excel(
                    output_path=f"data/exports/{dataset_id}_report.xlsx",
                    dataset_id=dataset_id,
                    include_evaluations=True
                )
                if success:
                    return f"✅ {message}"
                else:
                    return f"❌ {message}"
            except Exception as e:
                logger.error(f"导出失败: {e}")
                return f"❌ 导出失败: {str(e)}"

        # 绑定事件
        refresh_dashboard_btn.click(
            fn=refresh_dashboard,
            outputs=[dataset_selector, comparison_datasets]
        )

        enable_comparison.change(
            fn=toggle_comparison,
            inputs=[enable_comparison],
            outputs=[comparison_datasets]
        )

        load_stats_btn.click(
            fn=load_dashboard_data,
            inputs=[dataset_selector, enable_comparison, comparison_datasets, benchmark_filter, time_range],
            outputs=[overview_display, quality_analysis, issue_distribution, performance_metrics, benchmark_comparison]
        )

        dataset_selector.change(
            fn=load_dashboard_data,
            inputs=[dataset_selector, enable_comparison, comparison_datasets, benchmark_filter, time_range],
            outputs=[overview_display, quality_analysis, issue_distribution, performance_metrics, benchmark_comparison]
        )

        export_report_btn.click(
            fn=export_report,
            inputs=[dataset_selector],
            outputs=[export_status]
        )

    return dataset_selector, refresh_dashboard_btn
