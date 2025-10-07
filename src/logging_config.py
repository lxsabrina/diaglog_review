"""
日志配置模块
统一管理应用日志配置
"""
import logging
import logging.handlers
import os
from pathlib import Path


def setup_logging(log_dir: str = "logs", log_level: str = "INFO"):
    """
    配置应用日志

    Args:
        log_dir: 日志目录
        log_level: 日志级别
    """
    # 创建日志目录
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    # 日志文件路径
    log_file = log_path / "app.log"

    # 日志格式
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    # 创建formatter
    formatter = logging.Formatter(log_format, date_format)

    # 获取root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))

    # 清除已有的handlers
    root_logger.handlers.clear()

    # 文件Handler - 使用TimedRotatingFileHandler实现日志轮转
    file_handler = logging.handlers.TimedRotatingFileHandler(
        filename=log_file,
        when='midnight',  # 每天午夜轮转
        interval=1,
        backupCount=30,  # 保留30天
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # 控制台Handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 记录启动日志
    logger = logging.getLogger(__name__)
    logger.info("=" * 80)
    logger.info("应用启动 - 日志系统初始化完成")
    logger.info(f"日志文件: {log_file}")
    logger.info(f"日志级别: {log_level}")
    logger.info("=" * 80)


def get_logger(name: str) -> logging.Logger:
    """
    获取logger实例

    Args:
        name: logger名称，通常使用 __name__

    Returns:
        Logger实例
    """
    return logging.getLogger(name)
