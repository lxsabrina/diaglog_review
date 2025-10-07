"""
指标计算器模块
计算各类统计指标
"""
import logging
import numpy as np
from typing import Dict, Any, List
from src.database_schema import get_connection

logger = logging.getLogger(__name__)


class MetricsCalculator:
    """指标计算器"""

    def __init__(self):
        """初始化指标计算器"""
        pass

    def calculate_accuracy(self, dataset_id: str) -> Dict[str, Any]:
        """
        计算准确率

        Args:
            dataset_id: 数据集ID

        Returns:
            准确率统计信息
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            # 总体准确率
            cursor.execute("""
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct_count
                FROM manual_evaluations me
                JOIN conversations c ON me.conversation_id = c.conversation_id
                WHERE c.dataset_id = ?
            """, (dataset_id,))

            result = cursor.fetchone()
            total = result['total']
            correct_count = result['correct_count']
            overall_accuracy = (correct_count / total * 100) if total > 0 else 0

            # 按问题分类统计准确率
            cursor.execute("""
                SELECT
                    issue_category,
                    COUNT(*) as total,
                    SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct_count
                FROM manual_evaluations me
                JOIN conversations c ON me.conversation_id = c.conversation_id
                WHERE c.dataset_id = ? AND issue_category IS NOT NULL
                GROUP BY issue_category
            """, (dataset_id,))

            by_category = {}
            for row in cursor.fetchall():
                category = row['issue_category']
                cat_total = row['total']
                cat_correct = row['correct_count']
                accuracy = (cat_correct / cat_total * 100) if cat_total > 0 else 0
                by_category[category] = {
                    'total': cat_total,
                    'correct': cat_correct,
                    'accuracy': round(accuracy, 2)
                }

            conn.close()

            return {
                'overall_accuracy': round(overall_accuracy, 2),
                'total_evaluations': total,
                'correct_count': correct_count,
                'by_category': by_category
            }

        except Exception as e:
            logger.error(f"计算准确率失败: {e}")
            return {
                'overall_accuracy': 0,
                'total_evaluations': 0,
                'correct_count': 0,
                'by_category': {}
            }

    def calculate_latency_stats(self, dataset_id: str) -> Dict[str, Any]:
        """
        计算延迟统计

        Args:
            dataset_id: 数据集ID

        Returns:
            延迟统计信息
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            # 获取所有延迟数据
            cursor.execute("""
                SELECT
                    first_token_latency_ms,
                    total_latency_ms,
                    token_count
                FROM conversations
                WHERE dataset_id = ?
                    AND role = 'assistant'
                    AND first_token_latency_ms IS NOT NULL
                    AND total_latency_ms IS NOT NULL
                    AND token_count IS NOT NULL
            """, (dataset_id,))

            rows = cursor.fetchall()
            conn.close()

            if not rows:
                return self._empty_latency_stats()

            # 提取数据
            first_token_latencies = [row['first_token_latency_ms'] for row in rows]
            total_latencies = [row['total_latency_ms'] for row in rows]
            token_counts = [row['token_count'] for row in rows]

            # 计算续token延迟
            continue_token_latencies = []
            for total, first, count in zip(total_latencies, first_token_latencies, token_counts):
                if count > 1:
                    continue_latency = (total - first) / (count - 1)
                    continue_token_latencies.append(continue_latency)

            # 计算统计值
            first_token_stats = self._calculate_percentiles(first_token_latencies)
            continue_token_stats = self._calculate_percentiles(continue_token_latencies) if continue_token_latencies else {}

            return {
                'first_token': first_token_stats,
                'continue_token': continue_token_stats,
                'sample_count': len(rows)
            }

        except Exception as e:
            logger.error(f"计算延迟统计失败: {e}")
            return self._empty_latency_stats()

    def _calculate_percentiles(self, data: List[float]) -> Dict[str, float]:
        """计算百分位数"""
        if not data:
            return {}

        arr = np.array(data)
        return {
            'mean': round(float(np.mean(arr)), 2),
            'median': round(float(np.median(arr)), 2),
            'p50': round(float(np.percentile(arr, 50)), 2),
            'p90': round(float(np.percentile(arr, 90)), 2),
            'p95': round(float(np.percentile(arr, 95)), 2),
            'p99': round(float(np.percentile(arr, 99)), 2),
            'min': round(float(np.min(arr)), 2),
            'max': round(float(np.max(arr)), 2)
        }

    def _empty_latency_stats(self) -> Dict[str, Any]:
        """返回空的延迟统计"""
        return {
            'first_token': {},
            'continue_token': {},
            'sample_count': 0
        }

    def calculate_issue_distribution(self, dataset_id: str) -> Dict[str, int]:
        """
        计算问题分布

        Args:
            dataset_id: 数据集ID

        Returns:
            问题分类及数量
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT issue_category, COUNT(*) as count
                FROM manual_evaluations me
                JOIN conversations c ON me.conversation_id = c.conversation_id
                WHERE c.dataset_id = ? AND issue_category IS NOT NULL
                GROUP BY issue_category
                ORDER BY count DESC
            """, (dataset_id,))

            distribution = {}
            for row in cursor.fetchall():
                distribution[row['issue_category']] = row['count']

            conn.close()

            logger.debug(f"问题分布: {distribution}")
            return distribution

        except Exception as e:
            logger.error(f"计算问题分布失败: {e}")
            return {}

    def calculate_score_distribution(self, dataset_id: str) -> Dict[int, int]:
        """
        计算质量评分分布

        Args:
            dataset_id: 数据集ID

        Returns:
            评分及数量
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT quality_score, COUNT(*) as count
                FROM manual_evaluations me
                JOIN conversations c ON me.conversation_id = c.conversation_id
                WHERE c.dataset_id = ? AND quality_score IS NOT NULL
                GROUP BY quality_score
                ORDER BY quality_score
            """, (dataset_id,))

            distribution = {}
            for row in cursor.fetchall():
                distribution[row['quality_score']] = row['count']

            conn.close()

            return distribution

        except Exception as e:
            logger.error(f"计算评分分布失败: {e}")
            return {}


# 全局指标计算器实例
metrics_calculator = MetricsCalculator()
