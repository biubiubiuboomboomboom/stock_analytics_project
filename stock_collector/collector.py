import pandas as pd
from datetime import datetime, timedelta
from loguru import logger
import time
import config
from data_source import TushareAPI
from db import ClickHouseDB

class StockDataCollector:
    def __init__(self):
        self.api = TushareAPI()
        self.db = ClickHouseDB()
        logger.info("StockDataCollector initialized")
    
    def collect_history_data(self):
        """采集历史数据"""
        logger.info(f"Starting to collect {config.HISTORY_YEARS} years of historical data")
        
        # 获取股票列表
        stock_list = self.api.get_stock_list()
        total_stocks = len(stock_list)
        logger.info(f"Found {total_stocks} stocks to process")
        
        # 计算时间范围
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=365 * config.HISTORY_YEARS)).strftime('%Y%m%d')
        
        # 批量处理股票
        for i, row in enumerate(stock_list.itertuples(), 1):
            ts_code = row.ts_code
            logger.info(f"Processing {i}/{total_stocks}: {ts_code}")
            
            try:
                # 获取历史数据
                df = self.api.get_daily_data(ts_code, start_date, end_date)
                
                if not df.empty:
                    # 添加数据源标记
                    df['data_source'] = 'tushare'
                    
                    # 转换日期格式
                    df['trade_date'] = pd.to_datetime(df['trade_date'])
                    
                    # 检查数据库中是否已存在记录
                    min_date = df['trade_date'].min()
                    max_date = df['trade_date'].max()
                    existing_records = self.db.get_existing_records('daily_bars', [ts_code], min_date, max_date)
                    
                    # 过滤掉已存在的记录
                    if existing_records:
                        df_filtered = df[~df.apply(lambda row: (row['ts_code'], row['trade_date'].strftime('%Y-%m-%d')) in existing_records, axis=1)]
                        
                        if df_filtered.empty:
                            logger.info(f"All {len(df)} records already exist for {ts_code}, skipping")
                            continue
                        
                        logger.info(f"Filtered out {len(df) - len(df_filtered)} existing records for {ts_code}")
                        df = df_filtered
                    
                    # 插入数据库
                    if not df.empty:
                        self.db.insert_dataframe('daily_bars', df)
                        logger.info(f"Successfully inserted {len(df)} records for {ts_code}")
                else:
                    logger.warning(f"No data found for {ts_code}")
                
                # 避免频繁请求API
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error processing {ts_code}: {e}")
                continue
        
        logger.info("Historical data collection completed")
    
    def collect_daily_data(self):
        """采集每日数据"""
        logger.info("Starting to collect daily data")
        
        # 获取最新交易日
        latest_trade_date = self.api.get_latest_trade_date()
        if not latest_trade_date:
            logger.error("Failed to get latest trade date")
            return
        
        logger.info(f"Latest trade date: {latest_trade_date}")
        
        # 获取股票列表
        stock_list = self.api.get_stock_list()
        total_stocks = len(stock_list)
        logger.info(f"Found {total_stocks} stocks to process")
        
        # 批量处理股票
        for i, row in enumerate(stock_list.itertuples(), 1):
            ts_code = row.ts_code
            logger.info(f"Processing {i}/{total_stocks}: {ts_code}")
            
            try:
                # 获取当日数据
                df = self.api.get_daily_data(ts_code, latest_trade_date, latest_trade_date)
                
                if not df.empty:
                    # 添加数据源标记
                    df['data_source'] = 'tushare'
                    
                    # 转换日期格式
                    df['trade_date'] = pd.to_datetime(df['trade_date'])
                    
                    # 插入数据库
                    self.db.insert_dataframe('daily_bars', df)
                    
                    logger.info(f"Successfully inserted {len(df)} records for {ts_code}")
                else:
                    logger.warning(f"No data found for {ts_code} on {latest_trade_date}")
                
                # 避免频繁请求API
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Error processing {ts_code}: {e}")
                continue
        
        logger.info("Daily data collection completed")
    
    def validate_data(self, date=None):
        """验证数据完整性"""
        if not date:
            date = self.api.get_latest_trade_date()
            
        if not date:
            logger.error("Failed to get date for validation")
            return False
            
        logger.info(f"Validating data for {date}")
        
        # 获取股票列表
        stock_list = self.api.get_stock_list()
        total_stocks = len(stock_list)
        
        # 查询数据库中的记录数
        query = f"SELECT COUNT(*) FROM daily_bars WHERE trade_date = '{date}'"
        result = self.db.execute(query)
        count = result[0][0] if result else 0
        
        logger.info(f"Found {count} records for {date} in database")
        
        # 简单验证：记录数应该接近股票总数
        # 考虑到可能有停牌等情况，设置一个阈值
        threshold = 0.9  # 90%的股票应该有数据
        if count >= total_stocks * threshold:
            logger.info(f"Data validation passed: {count}/{total_stocks} stocks have data")
            return True
        else:
            logger.warning(f"Data validation failed: only {count}/{total_stocks} stocks have data")
            return False