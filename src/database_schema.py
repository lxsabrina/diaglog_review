"""
数据库Schema定义
定义所有数据库表结构
"""
import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def init_database(db_path: str = "data/database.db"):
    """
    初始化数据库，创建所有表

    Args:
        db_path: 数据库文件路径
    """
    # 确保目录存在
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"初始化数据库: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 数据集表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS datasets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 对话表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            dataset_id TEXT NOT NULL,
            turn_index INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content_ja TEXT NOT NULL,
            content_en TEXT,
            model_name TEXT,
            first_token_latency_ms INTEGER,
            total_latency_ms INTEGER,
            token_count INTEGER,
            timestamp DATETIME,
            metadata TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(conversation_id, turn_index),
            FOREIGN KEY(dataset_id) REFERENCES datasets(dataset_id)
        )
    """)

    # 人工标注表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS manual_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            evaluator_name TEXT NOT NULL,
            quality_score INTEGER CHECK(quality_score BETWEEN 1 AND 5),
            is_correct INTEGER,
            issue_category TEXT,
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(conversation_id) REFERENCES conversations(conversation_id)
        )
    """)

    # AI评估表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            evaluator_model TEXT NOT NULL,
            overall_score REAL,
            instruction_following REAL,
            factual_accuracy REAL,
            fluency REAL,
            helpfulness REAL,
            detected_issues TEXT,
            summary TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(conversation_id) REFERENCES conversations(conversation_id)
        )
    """)

    # 关键问题表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS key_issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id TEXT UNIQUE NOT NULL,
            conversation_id TEXT NOT NULL,
            issue_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            description TEXT NOT NULL,
            affected_turn INTEGER,
            root_cause TEXT,
            solution_suggestion TEXT,
            status TEXT DEFAULT 'open' CHECK(status IN ('open', 'fixed', 'wontfix')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(conversation_id) REFERENCES conversations(conversation_id)
        )
    """)

    # 模型重放对比表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS model_replays (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            baseline_model TEXT NOT NULL,
            target_model TEXT NOT NULL,
            replay_result TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(conversation_id) REFERENCES conversations(conversation_id)
        )
    """)

    # 创建索引
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_conversations_dataset
        ON conversations(dataset_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_conversations_id
        ON conversations(conversation_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_evaluations_conversation
        ON manual_evaluations(conversation_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_ai_evaluations_conversation
        ON ai_evaluations(conversation_id)
    """)

    conn.commit()
    conn.close()

    logger.info("数据库初始化完成")


def get_connection(db_path: str = "data/database.db") -> sqlite3.Connection:
    """
    获取数据库连接

    Args:
        db_path: 数据库文件路径

    Returns:
        数据库连接对象
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # 使用Row工厂，可以通过列名访问
    return conn
