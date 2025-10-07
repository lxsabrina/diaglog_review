"""
数据库操作函数
封装所有数据库CRUD操作
"""
import logging
import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from src.database_schema import get_connection

logger = logging.getLogger(__name__)


# ============== 数据集操作 ==============

def create_dataset(dataset_id: str, name: str, description: str = None) -> bool:
    """创建数据集"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO datasets (dataset_id, name, description)
            VALUES (?, ?, ?)
        """, (dataset_id, name, description))
        conn.commit()
        conn.close()
        logger.info(f"创建数据集: {dataset_id}")
        return True
    except Exception as e:
        logger.error(f"创建数据集失败: {e}")
        return False


def get_all_datasets() -> List[Dict[str, Any]]:
    """获取所有数据集"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM datasets ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()

        datasets = [dict(row) for row in rows]
        logger.debug(f"获取数据集列表，共{len(datasets)}个")
        return datasets
    except Exception as e:
        logger.error(f"获取数据集失败: {e}")
        return []


def get_dataset(dataset_id: str) -> Optional[Dict[str, Any]]:
    """获取指定数据集"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM datasets WHERE dataset_id = ?", (dataset_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return dict(row)
        return None
    except Exception as e:
        logger.error(f"获取数据集失败: {e}")
        return None


# ============== 对话操作 ==============

def insert_conversation_turn(
    conversation_id: str,
    dataset_id: str,
    turn_index: int,
    role: str,
    content_ja: str,
    content_en: str = None,
    model_name: str = None,
    first_token_latency_ms: int = None,
    total_latency_ms: int = None,
    token_count: int = None,
    timestamp: str = None,
    metadata: Dict = None
) -> bool:
    """插入对话轮次"""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        metadata_json = json.dumps(metadata) if metadata else None

        cursor.execute("""
            INSERT OR REPLACE INTO conversations (
                conversation_id, dataset_id, turn_index, role,
                content_ja, content_en, model_name,
                first_token_latency_ms, total_latency_ms, token_count,
                timestamp, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            conversation_id, dataset_id, turn_index, role,
            content_ja, content_en, model_name,
            first_token_latency_ms, total_latency_ms, token_count,
            timestamp, metadata_json
        ))

        conn.commit()
        conn.close()
        logger.debug(f"插入对话轮次: {conversation_id} - Turn {turn_index}")
        return True
    except Exception as e:
        logger.error(f"插入对话轮次失败: {e}")
        return False


def get_conversations_by_dataset(dataset_id: str) -> List[str]:
    """获取数据集中所有对话ID列表"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT conversation_id
            FROM conversations
            WHERE dataset_id = ?
            ORDER BY conversation_id
        """, (dataset_id,))
        rows = cursor.fetchall()
        conn.close()

        conversation_ids = [row['conversation_id'] for row in rows]
        logger.debug(f"数据集 {dataset_id} 共有 {len(conversation_ids)} 个对话")
        return conversation_ids
    except Exception as e:
        logger.error(f"获取对话列表失败: {e}")
        return []


def get_conversation_turns(conversation_id: str) -> List[Dict[str, Any]]:
    """获取对话的所有轮次"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM conversations
            WHERE conversation_id = ?
            ORDER BY turn_index
        """, (conversation_id,))
        rows = cursor.fetchall()
        conn.close()

        turns = []
        for row in rows:
            turn_dict = dict(row)
            # 解析metadata JSON
            if turn_dict.get('metadata'):
                turn_dict['metadata'] = json.loads(turn_dict['metadata'])
            turns.append(turn_dict)

        logger.debug(f"获取对话 {conversation_id} 共 {len(turns)} 轮")
        return turns
    except Exception as e:
        logger.error(f"获取对话轮次失败: {e}")
        return []


def update_translation(conversation_id: str, turn_index: int, content_en: str) -> bool:
    """更新翻译内容"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE conversations
            SET content_en = ?
            WHERE conversation_id = ? AND turn_index = ?
        """, (content_en, conversation_id, turn_index))
        conn.commit()
        conn.close()
        logger.debug(f"更新翻译: {conversation_id} Turn {turn_index}")
        return True
    except Exception as e:
        logger.error(f"更新翻译失败: {e}")
        return False


def get_conversations_without_translation(dataset_id: str = None) -> List[Tuple[str, int]]:
    """获取缺失翻译的对话"""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        if dataset_id:
            cursor.execute("""
                SELECT conversation_id, turn_index
                FROM conversations
                WHERE dataset_id = ? AND (content_en IS NULL OR content_en = '')
                ORDER BY conversation_id, turn_index
            """, (dataset_id,))
        else:
            cursor.execute("""
                SELECT conversation_id, turn_index
                FROM conversations
                WHERE content_en IS NULL OR content_en = ''
                ORDER BY conversation_id, turn_index
            """)

        rows = cursor.fetchall()
        conn.close()

        missing = [(row['conversation_id'], row['turn_index']) for row in rows]
        logger.debug(f"缺失翻译的对话轮次: {len(missing)}")
        return missing
    except Exception as e:
        logger.error(f"获取缺失翻译失败: {e}")
        return []


# ============== 人工标注操作 ==============

def save_manual_evaluation(
    conversation_id: str,
    evaluator_name: str,
    quality_score: int = None,
    is_correct: bool = None,
    issue_category: str = None,
    notes: str = None
) -> bool:
    """保存人工标注"""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # 将bool转为int (SQLite)
        is_correct_int = int(is_correct) if is_correct is not None else None

        cursor.execute("""
            INSERT INTO manual_evaluations (
                conversation_id, evaluator_name, quality_score,
                is_correct, issue_category, notes
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            conversation_id, evaluator_name, quality_score,
            is_correct_int, issue_category, notes
        ))

        conn.commit()
        conn.close()
        logger.info(f"保存人工标注: {conversation_id}")
        return True
    except Exception as e:
        logger.error(f"保存人工标注失败: {e}")
        return False


def get_manual_evaluation(conversation_id: str) -> Optional[Dict[str, Any]]:
    """获取对话的人工标注（最新一条）"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM manual_evaluations
            WHERE conversation_id = ?
            ORDER BY created_at DESC
            LIMIT 1
        """, (conversation_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            eval_dict = dict(row)
            # 将int转回bool
            if eval_dict.get('is_correct') is not None:
                eval_dict['is_correct'] = bool(eval_dict['is_correct'])
            return eval_dict
        return None
    except Exception as e:
        logger.error(f"获取人工标注失败: {e}")
        return None


# ============== AI评估操作 ==============

def save_ai_evaluation(
    conversation_id: str,
    evaluator_model: str,
    overall_score: float = None,
    instruction_following: float = None,
    factual_accuracy: float = None,
    fluency: float = None,
    helpfulness: float = None,
    detected_issues: List[Dict] = None,
    summary: str = None
) -> bool:
    """保存AI评估结果"""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        detected_issues_json = json.dumps(detected_issues) if detected_issues else None

        cursor.execute("""
            INSERT INTO ai_evaluations (
                conversation_id, evaluator_model, overall_score,
                instruction_following, factual_accuracy, fluency, helpfulness,
                detected_issues, summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            conversation_id, evaluator_model, overall_score,
            instruction_following, factual_accuracy, fluency, helpfulness,
            detected_issues_json, summary
        ))

        conn.commit()
        conn.close()
        logger.info(f"保存AI评估: {conversation_id}")
        return True
    except Exception as e:
        logger.error(f"保存AI评估失败: {e}")
        return False


def get_ai_evaluation(conversation_id: str) -> Optional[Dict[str, Any]]:
    """获取对话的AI评估（最新一条）"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM ai_evaluations
            WHERE conversation_id = ?
            ORDER BY created_at DESC
            LIMIT 1
        """, (conversation_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            eval_dict = dict(row)
            # 解析detected_issues JSON
            if eval_dict.get('detected_issues'):
                eval_dict['detected_issues'] = json.loads(eval_dict['detected_issues'])
            return eval_dict
        return None
    except Exception as e:
        logger.error(f"获取AI评估失败: {e}")
        return None


# ============== 统计查询 ==============

def get_dataset_statistics(dataset_id: str) -> Dict[str, Any]:
    """获取数据集统计信息"""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # 对话数
        cursor.execute("""
            SELECT COUNT(DISTINCT conversation_id) as conversation_count
            FROM conversations
            WHERE dataset_id = ?
        """, (dataset_id,))
        conversation_count = cursor.fetchone()['conversation_count']

        # 平均质量分
        cursor.execute("""
            SELECT AVG(quality_score) as avg_score
            FROM manual_evaluations me
            JOIN conversations c ON me.conversation_id = c.conversation_id
            WHERE c.dataset_id = ?
        """, (dataset_id,))
        result = cursor.fetchone()
        avg_score = result['avg_score'] if result['avg_score'] else 0

        # 准确率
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
        accuracy = (correct_count / total * 100) if total > 0 else 0

        # 问题数
        cursor.execute("""
            SELECT COUNT(*) as issue_count
            FROM manual_evaluations me
            JOIN conversations c ON me.conversation_id = c.conversation_id
            WHERE c.dataset_id = ? AND me.issue_category != 'no_issue'
        """, (dataset_id,))
        issue_count = cursor.fetchone()['issue_count']

        conn.close()

        stats = {
            'conversation_count': conversation_count,
            'avg_quality_score': round(avg_score, 2),
            'accuracy': round(accuracy, 2),
            'issue_count': issue_count
        }

        logger.debug(f"数据集统计: {dataset_id} - {stats}")
        return stats

    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        return {
            'conversation_count': 0,
            'avg_quality_score': 0,
            'accuracy': 0,
            'issue_count': 0
        }


def get_conversation_summary(conversation_id: str) -> Dict[str, Any]:
    """获取对话摘要信息"""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # 基本信息
        cursor.execute("""
            SELECT COUNT(*) as turn_count
            FROM conversations
            WHERE conversation_id = ?
        """, (conversation_id,))
        turn_count = cursor.fetchone()['turn_count']

        # 人工评估
        manual_eval = get_manual_evaluation(conversation_id)
        quality_score = manual_eval.get('quality_score') if manual_eval else None
        issue_category = manual_eval.get('issue_category') if manual_eval else None

        # AI评估
        ai_eval = get_ai_evaluation(conversation_id)
        ai_score = ai_eval.get('overall_score') if ai_eval else None

        conn.close()

        return {
            'conversation_id': conversation_id,
            'turn_count': turn_count,
            'quality_score': quality_score,
            'ai_score': ai_score,
            'issue_category': issue_category,
            'has_evaluation': manual_eval is not None
        }

    except Exception as e:
        logger.error(f"获取对话摘要失败: {e}")
        return {}
