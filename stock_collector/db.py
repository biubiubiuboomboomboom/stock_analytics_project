from clickhouse_driver import Client
from loguru import logger
import config

class ClickHouseDB:
    def __init__(self):
        self.client = Client(
            host=config.CLICKHOUSE_HOST,
            port=config.CLICKHOUSE_PORT,
            user=config.CLICKHOUSE_USER,
            password=config.CLICKHOUSE_PASSWORD,
            database=config.CLICKHOUSE_DATABASE
        )
        logger.info(f"Connected to ClickHouse at {config.CLICKHOUSE_HOST}:{config.CLICKHOUSE_PORT}")
    
    def execute(self, query, params=None):
        """执行SQL查询"""
        try:
            return self.client.execute(query, params or {})
        except Exception as e:
            logger.error(f"ClickHouse query error: {e}")
            raise
    
    def insert_dataframe(self, table_name, df):
        """批量插入DataFrame数据
        
        Args:
            table_name: 表名
            df: 数据DataFrame
        """
        if df.empty:
            logger.warning(f"Empty dataframe, skipping insert to {table_name}")
            return 0
        
        try:
            # 将DataFrame转换为字典列表
            data = df.to_dict('records')
            
            # 执行批量插入
            self.client.execute(
                f"INSERT INTO {table_name} VALUES",
                data
            )
            logger.info(f"Inserted {len(data)} records into {table_name}")
            return len(data)
        except Exception as e:
            logger.error(f"Failed to insert data into {table_name}: {e}")
            raise
            
    def get_existing_records(self, table_name, ts_codes, start_date, end_date):
        """获取指定时间范围内已存在的记录
        
        Args:
            table_name: 表名
            ts_codes: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            set: 包含(ts_code, trade_date)元组的集合
        """
        if not ts_codes:
            return set()
            
        try:
            # 构建查询
            query = f"""
            SELECT ts_code, trade_date FROM {table_name}
            WHERE ts_code IN {tuple(ts_codes) if len(ts_codes) > 1 else f"('{ts_codes[0]}')"} 
            AND trade_date BETWEEN '{start_date}' AND '{end_date}'
            """
            
            # 执行查询
            existing_records = self.execute(query)
            
            # 创建已存在记录的集合，用于快速查找
            existing_set = {(r[0], r[1].strftime('%Y-%m-%d')) for r in existing_records}
            
            logger.info(f"Found {len(existing_set)} existing records in {table_name}")
            return existing_set
        except Exception as e:
            logger.error(f"Failed to get existing records from {table_name}: {e}")
            return set()
    
    def check_table_exists(self, table_name):
        """检查表是否存在"""
        result = self.execute(f"EXISTS TABLE {table_name}")
        return result[0][0] == 1
    
    def get_latest_date(self, table_name, ts_code=None):
        """获取最新数据日期"""
        query = f"SELECT MAX(trade_date) FROM {table_name}"
        if ts_code:
            query += f" WHERE ts_code = '{ts_code}'"
        
        result = self.execute(query)
        return result[0][0] if result[0][0] else None