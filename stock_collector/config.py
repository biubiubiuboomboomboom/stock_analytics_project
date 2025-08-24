import os
from dotenv import load_dotenv
import logging

# 加载环境变量
load_dotenv()

# 从文件读取敏感信息的函数
def read_secret_from_file(file_path, default_value=''):
    """从文件读取敏感信息，如果文件不存在则返回默认值"""
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r') as f:
                return f.read().strip()
        else:
            logging.warning(f"密钥文件 {file_path} 不存在，使用默认值")
            return default_value
    except Exception as e:
        logging.error(f"读取密钥文件 {file_path} 失败: {str(e)}")
        return default_value

# 密钥文件路径
SECRETS_DIR = os.getenv('SECRETS_DIR', os.path.join(os.path.dirname(os.path.dirname(__file__)), 'secrets'))
TUSHARE_TOKEN_FILE = os.path.join(SECRETS_DIR, 'tushare_token')
CLICKHOUSE_PASSWORD_FILE = os.getenv('CLICKHOUSE_PASSWORD_FILE', os.path.join(SECRETS_DIR, 'clickhouse_password'))

# Tushare配置 - 优先从环境变量读取，如果不存在则从密钥文件读取
TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN') or read_secret_from_file(TUSHARE_TOKEN_FILE, '')

# ClickHouse配置
CLICKHOUSE_HOST = os.getenv('CLICKHOUSE_HOST', 'localhost')
CLICKHOUSE_PORT = int(os.getenv('CLICKHOUSE_PORT', '9000'))
CLICKHOUSE_USER = os.getenv('CLICKHOUSE_USER', 'default')
CLICKHOUSE_PASSWORD = read_secret_from_file(CLICKHOUSE_PASSWORD_FILE, os.getenv('CLICKHOUSE_PASSWORD', ''))
CLICKHOUSE_DATABASE = os.getenv('CLICKHOUSE_DATABASE', 'stock_data')

# 数据配置
STOCK_EXCHANGE_LIST = ['SSE', 'SZSE']  # 上交所和深交所
HISTORY_YEARS = 5  # 历史数据年限
BATCH_SIZE = 1000  # 批量处理数据大小

# 日志配置
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')