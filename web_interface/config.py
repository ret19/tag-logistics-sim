"""
物流仿真WEB服务器配置
"""
import os
import logging
from pathlib import Path

class Config:
    """服务器配置类"""

    # 基础配置
    PROJECT_ROOT = Path(__file__).parent.parent
    HOST = '127.0.0.1'
    PORT = 5000
    DEBUG = False

    # 仿真配置
    SIMULATION_TIMEOUT = 30  # 秒
    MAX_RESULTS_STORED = 100  # 最大存储结果数
    MAX_RESULTS_AGE = 3600  # 结果过期时间（秒，1小时）
    SAVE_TEMP_FILES = False  # 是否保存临时输入/输出文件（调试用）
    USE_SUBPROCESS_FALLBACK = True  # 直接调用失败时是否回退到子进程模式

    # 路径配置
    TEMP_DIR = PROJECT_ROOT / 'tmp'
    LOGS_DIR = PROJECT_ROOT / 'logs'

    # 输入输出文件模式
    INPUT_FILE_PATTERN = 'sim_input_{timestamp}.json'
    OUTPUT_FILE_PATTERN = 'sim_output_{timestamp}.json'

    # Godot项目路径（如果存在）
    GODOT_PROJECT_PATH = PROJECT_ROOT.parent / 'godot_project'

    # 日志配置
    LOG_LEVEL = logging.INFO
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    @classmethod
    def ensure_directories(cls):
        """确保必要的目录存在"""
        directories = [cls.TEMP_DIR, cls.LOGS_DIR]

        for directory in directories:
            if not directory.exists():
                directory.mkdir(parents=True, exist_ok=True)
                logging.info(f"创建目录: {directory}")

    @classmethod
    def get_temp_file_path(cls, pattern: str, timestamp: str) -> Path:
        """获取临时文件路径"""
        cls.ensure_directories()
        filename = pattern.format(timestamp=timestamp)
        return cls.TEMP_DIR / filename

    @classmethod
    def setup_logging(cls):
        """配置日志系统"""
        cls.ensure_directories()

        # 创建日志文件处理器
        log_file = cls.LOGS_DIR / 'web_server.log'

        # 配置根日志记录器
        logging.basicConfig(
            level=cls.LOG_LEVEL,
            format=cls.LOG_FORMAT,
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )

# 初始化配置
Config.setup_logging()