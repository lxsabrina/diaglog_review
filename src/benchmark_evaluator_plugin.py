"""
Benchmark评估插件接口

这是一个插件式接口，用户可以自己实现评估逻辑。
支持集成lm-eval、OpenCompass等评估框架。

接口定义:
- 输入: 对话数据、模型配置、评估配置
- 输出: 标准化的评估结果

用户只需要实现 `run_benchmark_evaluation` 函数即可。
"""

import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


def run_benchmark_evaluation(
    conversations: List[Dict[str, Any]],
    model_config: Dict[str, Any],
    benchmark_config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    运行Benchmark评估（用户自定义实现）

    参数:
        conversations: 对话数据列表
            [
                {
                    'conversation_id': str,
                    'turns': [
                        {
                            'turn_index': int,
                            'role': 'user' or 'assistant',
                            'content_ja': str,
                            'content_en': str,
                            'model_name': str,
                            ...
                        },
                        ...
                    ]
                },
                ...
            ]

        model_config: 模型配置
            {
                'model_id': str,           # 模型ID
                'model_name': str,         # 模型名称
                'provider': str,           # provider类型 (openai, claude, custom等)
                'provider_config': {       # provider配置
                    'api_key': str,
                    'base_url': str,
                    'timeout': int
                },
                'temperature': float,
                'max_tokens': int
            }

        benchmark_config: Benchmark配置
            {
                'benchmark_type': str,     # benchmark类型 (mmlu, ceval, custom等)
                'batch_size': int,         # 批次大小
                'timeout': int,            # 超时时间(秒)
                'custom_params': dict      # 自定义参数
            }

    返回:
        {
            'status': 'success' or 'failed',
            'message': str,                    # 状态消息
            'results': {                       # 评估结果
                'overall_score': float,        # 总分 (0-100)
                'accuracy': float,             # 准确率 (0-100)
                'metrics': {                   # 详细指标
                    'metric_name': float,
                    ...
                },
                'conversation_results': [      # 每条对话的结果
                    {
                        'conversation_id': str,
                        'score': float,
                        'passed': bool,
                        'details': dict
                    },
                    ...
                ]
            },
            'error': str or None               # 错误信息（如果失败）
        }

    示例实现（请根据需要修改）:
    """

    try:
        logger.info(f"开始Benchmark评估: {len(conversations)} 条对话")

        # ============================================================
        # 这里是用户自定义实现区域
        # ============================================================

        # 示例1: 使用lm-eval
        # from lm_eval import evaluator
        # results = evaluator.simple_evaluate(
        #     model=model_config['model_name'],
        #     tasks=benchmark_config.get('tasks', ['mmlu']),
        #     ...
        # )

        # 示例2: 使用OpenCompass
        # from opencompass.models import OpenAI
        # from opencompass.partitioners import NaivePartitioner
        # from opencompass.runners import LocalRunner
        # from opencompass.tasks import OpenICLInferTask
        # ...

        # 示例3: 自定义评估逻辑
        total_score = 0.0
        passed_count = 0
        conversation_results = []

        for conv in conversations:
            # 对每条对话进行评估
            conv_id = conv['conversation_id']
            turns = conv['turns']

            # 这里实现你的评估逻辑
            # 例如: 检查回答准确性、计算BLEU/ROUGE分数等

            # 示例: 简单的长度检查（请替换为真实评估）
            score = 0.0
            for turn in turns:
                if turn['role'] == 'assistant':
                    content = turn.get('content_en', turn.get('content_ja', ''))
                    # 示例评分逻辑（请替换）
                    if len(content) > 10:
                        score += 50

            score = min(score, 100.0)
            passed = score >= 60.0

            if passed:
                passed_count += 1

            total_score += score

            conversation_results.append({
                'conversation_id': conv_id,
                'score': score,
                'passed': passed,
                'details': {
                    'turn_count': len(turns),
                    'note': '请替换为真实评估结果'
                }
            })

        # 计算总体指标
        overall_score = total_score / len(conversations) if conversations else 0.0
        accuracy = (passed_count / len(conversations) * 100) if conversations else 0.0

        # ============================================================
        # 用户自定义实现区域结束
        # ============================================================

        # 返回标准格式
        return {
            'status': 'success',
            'message': f'评估完成: {len(conversations)} 条对话',
            'results': {
                'overall_score': overall_score,
                'accuracy': accuracy,
                'metrics': {
                    'passed_count': passed_count,
                    'failed_count': len(conversations) - passed_count,
                    'total_count': len(conversations)
                },
                'conversation_results': conversation_results
            },
            'error': None
        }

    except Exception as e:
        logger.error(f"Benchmark评估失败: {e}", exc_info=True)
        return {
            'status': 'failed',
            'message': f'评估失败: {str(e)}',
            'results': None,
            'error': str(e)
        }


def validate_evaluation_result(result: Dict[str, Any]) -> bool:
    """
    验证评估结果格式是否正确

    参数:
        result: 评估结果字典

    返回:
        bool: 格式是否正确
    """
    required_keys = ['status', 'message', 'results', 'error']

    if not all(key in result for key in required_keys):
        logger.error(f"评估结果缺少必需字段: {required_keys}")
        return False

    if result['status'] not in ['success', 'failed']:
        logger.error(f"无效的status值: {result['status']}")
        return False

    if result['status'] == 'success' and not result['results']:
        logger.error("status为success但results为空")
        return False

    if result['status'] == 'success':
        results = result['results']
        required_result_keys = ['overall_score', 'accuracy', 'metrics', 'conversation_results']
        if not all(key in results for key in required_result_keys):
            logger.error(f"results缺少必需字段: {required_result_keys}")
            return False

    return True


# ============================================================
# 以下是辅助函数，用户可以选择使用
# ============================================================

def prepare_conversations_for_evaluation(dataset_id: str) -> List[Dict[str, Any]]:
    """
    从数据库加载对话数据并格式化

    参数:
        dataset_id: 数据集ID

    返回:
        格式化的对话列表
    """
    from src.database_function import get_conversations_by_dataset, get_conversation_turns

    conv_ids = get_conversations_by_dataset(dataset_id)
    conversations = []

    for conv_id in conv_ids:
        turns = get_conversation_turns(conv_id)
        conversations.append({
            'conversation_id': conv_id,
            'turns': turns
        })

    return conversations


def save_evaluation_results_to_db(results: Dict[str, Any], dataset_id: str) -> bool:
    """
    保存评估结果到数据库

    参数:
        results: 评估结果
        dataset_id: 数据集ID

    返回:
        bool: 是否成功
    """
    try:
        from src.database_function import save_ai_evaluation

        if results['status'] != 'success':
            logger.error(f"评估失败，不保存结果: {results['message']}")
            return False

        conversation_results = results['results']['conversation_results']

        for conv_result in conversation_results:
            conv_id = conv_result['conversation_id']

            # 构建评估数据（适配现有数据库schema）
            evaluation_data = {
                'conversation_id': conv_id,
                'model_name': 'benchmark_evaluator',
                'overall_score': conv_result['score'],
                'dimensions': {
                    'accuracy': conv_result['score'],
                    'passed': conv_result['passed']
                },
                'issue_detected': not conv_result['passed'],
                'issue_category': 'benchmark_failed' if not conv_result['passed'] else None,
                'notes': str(conv_result.get('details', {}))
            }

            save_ai_evaluation(evaluation_data)

        logger.info(f"保存 {len(conversation_results)} 条评估结果到数据库")
        return True

    except Exception as e:
        logger.error(f"保存评估结果失败: {e}", exc_info=True)
        return False
