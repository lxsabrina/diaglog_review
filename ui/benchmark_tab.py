"""
Benchmark评估Tab
支持两个模型在标准数据集上的对比评估
"""
import gradio as gr
import logging
from src.database_function import get_all_datasets
from src.config_loader import config

logger = logging.getLogger(__name__)


def create_benchmark_tab():
    """创建Benchmark评估Tab"""

    with gr.Tab("Benchmark评估"):
        gr.Markdown("## 模型Benchmark评估")
        gr.Markdown("在标准数据集上评估两个模型的性能对比")

        with gr.Row():
            # 左侧：评估配置（scale=1）
            with gr.Column(scale=1):
                gr.Markdown("### 评估配置")

                # 数据集选择
                benchmark_dataset = gr.Dropdown(
                    label="Benchmark数据集",
                    choices=[],
                    interactive=True,
                    info="选择用于评估的数据集"
                )
                refresh_benchmark_datasets_btn = gr.Button("刷新数据集", size="sm")

                gr.Markdown("---\n### 模型选择")

                # 获取dialog模型列表
                models_config = config.load_yaml('models.yaml')
                dialog_models = [(m['name'], m['id']) for m in models_config.get('dialog_models', [])]

                model_a_selector = gr.Dropdown(
                    label="模型 A",
                    choices=dialog_models,
                    value=dialog_models[0][1] if len(dialog_models) > 0 else None,
                    info="第一个待评估模型"
                )

                model_b_selector = gr.Dropdown(
                    label="模型 B",
                    choices=dialog_models,
                    value=dialog_models[1][1] if len(dialog_models) > 1 else None,
                    info="第二个待评估模型"
                )

                gr.Markdown("---\n### 评估参数")

                eval_metrics = gr.CheckboxGroup(
                    label="评估指标",
                    choices=[
                        ("指令跟随", "instruction_following"),
                        ("事实准确性", "factual_accuracy"),
                        ("流畅度", "fluency"),
                        ("有用性", "helpfulness"),
                        ("响应时间", "latency")
                    ],
                    value=["instruction_following", "factual_accuracy", "fluency", "helpfulness"],
                    info="选择要评估的指标"
                )

                use_ai_eval = gr.Checkbox(
                    label="使用AI自动评估",
                    value=True,
                    info="使用LLM自动评估对话质量"
                )

                max_conversations = gr.Slider(
                    minimum=10,
                    maximum=1000,
                    step=10,
                    value=100,
                    label="最大评估对话数",
                    info="限制评估的对话数量"
                )

                gr.Markdown("---\n### 评估实现代码")

                benchmark_code_file_selector = gr.Dropdown(
                    label="选择评估实现文件",
                    choices=[
                        ("src/benchmark_evaluator_plugin.py - 评估插件接口", "src/benchmark_evaluator_plugin.py"),
                    ],
                    value="src/benchmark_evaluator_plugin.py",
                    info="编辑评估实现代码（支持lm-eval、OpenCompass等）"
                )

                load_benchmark_code_btn = gr.Button("加载代码", size="sm")

                gr.Markdown("---")

                start_benchmark_btn = gr.Button("🚀 开始评估", variant="primary", size="lg")
                stop_benchmark_btn = gr.Button("⏹️ 停止评估", size="sm")

            # 右侧：评估结果（scale=3）
            with gr.Column(scale=3):
                gr.Markdown("### 评估进度与结果")

                # 评估进度
                eval_progress = gr.Textbox(
                    label="评估进度",
                    lines=3,
                    interactive=False,
                    value="等待开始评估..."
                )

                eval_progress_bar = gr.Progress()

                # 结果展示区域
                with gr.Tabs():
                    # Tab 1: 总体对比
                    with gr.Tab("总体对比"):
                        overall_comparison = gr.Markdown(
                            "*评估完成后显示结果*",
                            elem_classes="scrollable-conversation",
                            height=600
                        )

                    # Tab 2: 详细指标
                    with gr.Tab("详细指标"):
                        detailed_metrics = gr.Markdown(
                            "*评估完成后显示详细指标*",
                            elem_classes="scrollable-conversation",
                            height=600
                        )

                    # Tab 3: 问题分析
                    with gr.Tab("问题分析"):
                        issue_analysis = gr.Markdown(
                            "*评估完成后显示问题分析*",
                            elem_classes="scrollable-conversation",
                            height=600
                        )

                    # Tab 4: 性能对比
                    with gr.Tab("性能对比"):
                        performance_comparison = gr.Markdown(
                            "*评估完成后显示性能对比*",
                            elem_classes="scrollable-conversation",
                            height=600
                        )

                    # Tab 5: 代码编辑器
                    with gr.Tab("代码编辑器"):
                        gr.Markdown("### 评估实现代码编辑器")
                        gr.Markdown("编辑评估插件代码，实现自定义评估逻辑（支持lm-eval、OpenCompass等框架）")

                        benchmark_code_editor = gr.Code(
                            label="代码编辑器",
                            language="python",
                            lines=30,
                            value="# 点击左侧\"加载代码\"按钮加载文件内容"
                        )

                        with gr.Row():
                            save_benchmark_code_btn = gr.Button("保存代码", variant="primary")
                            benchmark_code_status = gr.Textbox(label="状态", lines=1, scale=2)

                        gr.Markdown("---\n### 使用说明")
                        gr.Markdown("""
                        - **插件接口**: 实现 `run_benchmark_evaluation()` 函数即可
                        - **输入**: 对话数据、模型配置、评估配置
                        - **输出**: 标准化的评估结果（overall_score、accuracy、metrics、conversation_results）
                        - **支持集成**: lm-eval、OpenCompass或自定义评估逻辑
                        - **修改后**: 需要重启应用才能生效
                        - **注意**: 建议先备份原文件
                        """)

                # 导出结果
                gr.Markdown("---")
                with gr.Row():
                    export_benchmark_btn = gr.Button("📥 导出评估报告", size="sm")
                    export_status = gr.Textbox(label="导出状态", lines=1)

        # 状态变量
        benchmark_running = gr.State(False)
        benchmark_results = gr.State(None)

        # 事件处理函数
        def refresh_benchmark_datasets():
            """刷新数据集列表"""
            datasets = get_all_datasets()
            choices = [(f"{ds['name']} ({ds['dataset_id']})", ds['dataset_id']) for ds in datasets]
            return gr.Dropdown(choices=choices)

        def start_benchmark(dataset_id, model_a, model_b, metrics, use_ai, max_convs):
            """
            开始Benchmark评估

            参数:
                dataset_id: 数据集ID
                model_a: 模型A的ID
                model_b: 模型B的ID
                metrics: 评估指标列表
                use_ai: 是否使用AI评估
                max_convs: 最大对话数

            返回:
                (进度信息, 是否运行中, 总体对比, 详细指标, 问题分析, 性能对比)
            """
            if not dataset_id or not model_a or not model_b:
                return "请选择数据集和模型", False, "*请先配置评估参数*", "*请先配置评估参数*", "*请先配置评估参数*", "*请先配置评估参数*"

            if model_a == model_b:
                return "模型A和模型B不能相同", False, "*请先配置评估参数*", "*请先配置评估参数*", "*请先配置评估参数*", "*请先配置评估参数*"

            try:
                # TODO: 实际的benchmark评估逻辑由用户实现
                # 这里调用后端API接口（预留）
                from src.benchmark_evaluator import run_benchmark_evaluation

                logger.info(f"开始Benchmark评估: dataset={dataset_id}, modelA={model_a}, modelB={model_b}")

                # 调用后端评估API
                results = run_benchmark_evaluation(
                    dataset_id=dataset_id,
                    model_a_id=model_a,
                    model_b_id=model_b,
                    metrics=metrics,
                    use_ai_evaluation=use_ai,
                    max_conversations=int(max_convs)
                )

                # 格式化结果展示
                overall_md = format_overall_comparison(results)
                detailed_md = format_detailed_metrics(results)
                issue_md = format_issue_analysis(results)
                perf_md = format_performance_comparison(results)

                return (
                    f"✅ 评估完成！共评估 {results.get('total_conversations', 0)} 个对话",
                    False,
                    overall_md,
                    detailed_md,
                    issue_md,
                    perf_md
                )

            except ImportError:
                # 如果后端API还未实现，返回模拟数据
                logger.warning("Benchmark评估API未实现，返回模拟数据")
                return (
                    "⚠️ Benchmark评估API未实现，显示模拟数据",
                    False,
                    generate_mock_overall_comparison(model_a, model_b),
                    generate_mock_detailed_metrics(model_a, model_b),
                    generate_mock_issue_analysis(model_a, model_b),
                    generate_mock_performance_comparison(model_a, model_b)
                )
            except Exception as e:
                logger.error(f"Benchmark评估失败: {e}")
                return (
                    f"❌ 评估失败: {str(e)}",
                    False,
                    f"**错误:** {str(e)}",
                    f"**错误:** {str(e)}",
                    f"**错误:** {str(e)}",
                    f"**错误:** {str(e)}"
                )

        def stop_benchmark():
            """停止Benchmark评估"""
            # TODO: 实现停止逻辑
            return "⏹️ 评估已停止", False

        def export_benchmark_report(results):
            """导出Benchmark评估报告"""
            if not results:
                return "请先完成评估"

            try:
                # TODO: 实现导出逻辑
                from src.data_manager import export_benchmark_report
                success, filepath = export_benchmark_report(results)
                if success:
                    return f"✅ 报告已导出: {filepath}"
                else:
                    return "❌ 导出失败"
            except ImportError:
                return "⚠️ 导出功能未实现"
            except Exception as e:
                return f"❌ 导出失败: {str(e)}"

        def format_overall_comparison(results):
            """格式化总体对比结果"""
            md = "# Benchmark评估总体对比\n\n"
            md += f"**数据集:** {results.get('dataset_id', 'unknown')}\n\n"
            md += f"**评估对话数:** {results.get('total_conversations', 0)}\n\n"
            md += "---\n\n"

            md += "## 模型对比\n\n"
            md += "| 指标 | 模型A | 模型B | 胜出 |\n"
            md += "|------|-------|-------|------|\n"

            for metric, scores in results.get('metrics', {}).items():
                model_a_score = scores.get('model_a', 0)
                model_b_score = scores.get('model_b', 0)
                winner = "A" if model_a_score > model_b_score else ("B" if model_b_score > model_a_score else "平")
                md += f"| {metric} | {model_a_score:.2f} | {model_b_score:.2f} | {winner} |\n"

            return md

        def format_detailed_metrics(results):
            """格式化详细指标"""
            md = "# 详细指标分析\n\n"
            # TODO: 实现详细格式化
            md += "*详细指标数据*\n"
            return md

        def format_issue_analysis(results):
            """格式化问题分析"""
            md = "# 问题分析\n\n"
            # TODO: 实现问题分析格式化
            md += "*问题分布统计*\n"
            return md

        def format_performance_comparison(results):
            """格式化性能对比"""
            md = "# 性能对比\n\n"
            # TODO: 实现性能对比格式化
            md += "*延迟和吞吐量统计*\n"
            return md

        # 模拟数据生成函数（用于演示）
        def generate_mock_overall_comparison(model_a, model_b):
            """生成模拟的总体对比数据"""
            md = "# Benchmark评估总体对比（模拟数据）\n\n"
            md += f"**模型A:** {model_a}\n\n"
            md += f"**模型B:** {model_b}\n\n"
            md += f"**评估对话数:** 100\n\n"
            md += "---\n\n"

            md += "## 模型对比\n\n"
            md += "| 指标 | 模型A | 模型B | 胜出 |\n"
            md += "|------|-------|-------|------|\n"
            md += "| 指令跟随 | 4.2 | 4.5 | B |\n"
            md += "| 事实准确性 | 4.0 | 3.8 | A |\n"
            md += "| 流畅度 | 4.3 | 4.4 | B |\n"
            md += "| 有用性 | 4.1 | 4.2 | B |\n"
            md += "| 平均响应时间 | 1.2s | 0.8s | B |\n\n"

            md += "**总结:** 模型B在大多数指标上表现更好\n"

            return md

        def generate_mock_detailed_metrics(model_a, model_b):
            """生成模拟的详细指标"""
            return f"# 详细指标（模拟）\n\n模型A: {model_a}\n\n模型B: {model_b}\n\n*模拟数据展示*"

        def generate_mock_issue_analysis(model_a, model_b):
            """生成模拟的问题分析"""
            return f"# 问题分析（模拟）\n\n模型A: {model_a}\n\n模型B: {model_b}\n\n*模拟数据展示*"

        def generate_mock_performance_comparison(model_a, model_b):
            """生成模拟的性能对比"""
            return f"# 性能对比（模拟）\n\n模型A: {model_a}\n\n模型B: {model_b}\n\n*模拟数据展示*"

        def load_benchmark_code(file_path):
            """加载评估实现代码"""
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    code = f.read()
                return code
            except Exception as e:
                logger.error(f"加载代码失败: {e}")
                return f"# 加载失败: {e}"

        def save_benchmark_code(file_path, code):
            """保存评估实现代码"""
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(code)
                return f"✅ 代码已保存到 {file_path}，请重启应用生效"
            except Exception as e:
                logger.error(f"保存代码失败: {e}")
                return f"❌ 保存失败: {e}"

        # 绑定事件
        refresh_benchmark_datasets_btn.click(
            fn=refresh_benchmark_datasets,
            outputs=[benchmark_dataset]
        )

        start_benchmark_btn.click(
            fn=start_benchmark,
            inputs=[
                benchmark_dataset, model_a_selector, model_b_selector,
                eval_metrics, use_ai_eval, max_conversations
            ],
            outputs=[
                eval_progress, benchmark_running,
                overall_comparison, detailed_metrics,
                issue_analysis, performance_comparison
            ]
        )

        stop_benchmark_btn.click(
            fn=stop_benchmark,
            outputs=[eval_progress, benchmark_running]
        )

        export_benchmark_btn.click(
            fn=export_benchmark_report,
            inputs=[benchmark_results],
            outputs=[export_status]
        )

        # 代码编辑器事件绑定
        load_benchmark_code_btn.click(
            fn=load_benchmark_code,
            inputs=[benchmark_code_file_selector],
            outputs=[benchmark_code_editor]
        )

        benchmark_code_file_selector.change(
            fn=load_benchmark_code,
            inputs=[benchmark_code_file_selector],
            outputs=[benchmark_code_editor]
        )

        save_benchmark_code_btn.click(
            fn=save_benchmark_code,
            inputs=[benchmark_code_file_selector, benchmark_code_editor],
            outputs=[benchmark_code_status]
        )

    return benchmark_dataset, start_benchmark_btn
