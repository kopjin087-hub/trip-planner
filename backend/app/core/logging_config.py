"""使用 loguru 统一日志配置

控制台: 彩色格式，开发时 DEBUG 级别
文件:   backend/logs/app.log，按天轮转，保留7天
"""

import sys
from pathlib import Path
from loguru import logger


LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"
LOG_FILE = LOG_DIR / "app.log"

# 移除默认 handler
logger.remove()


def setup_logging(log_level: str = "INFO") -> None:
    """初始化 loguru 双通道日志: 控制台 + 文件"""
    LOG_DIR.mkdir(exist_ok=True)

    # 控制台: 彩色 + 简洁格式
    logger.add(
        sys.stdout,
        level=log_level,
        colorize=True,
        format=(
            "<green>{time:HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}:{line}</cyan> | "
            "<level>{message}</level>"
        ),
    )

    # 文件: 完整信息 + 自动轮转
    logger.add(
        str(LOG_FILE),
        level="DEBUG",
        rotation="1 day",
        retention="7 days",
        encoding="utf-8",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{line} | {message}",
    )

    logger.info(f"日志系统初始化完成 (level={log_level}, file={LOG_FILE})")


def get_logger(name: str = __name__):
    """获取带有模块名的 logger（等价于 loguru.logger.bind(name=name)）"""
    return logger.bind(name=name)
