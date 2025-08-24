import schedule
import time
from datetime import datetime
import argparse
from loguru import logger
import sys
import os

from collector import StockDataCollector

# 配置日志
logger.remove()
logger.add(
    sys.stderr,
    level="INFO",
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
)
logger.add(
    "logs/stock_data_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
)

def collect_history():
    """采集历史数据"""
    collector = StockDataCollector()
    collector.collect_history_data()

def collect_daily():
    """采集每日数据"""
    # 检查是否是交易日
    collector = StockDataCollector()
    latest_trade_date = collector.api.get_latest_trade_date()
    
    if not latest_trade_date:
        logger.warning("Failed to get latest trade date, skipping daily collection")
        return
        
    today = datetime.now().strftime('%Y%m%d')
    if latest_trade_date != today:
        logger.info(f"Today {today} is not a trading day, latest trading day is {latest_trade_date}")
        return
        
    logger.info(f"Starting daily collection for {today}")
    collector.collect_daily_data()
    
    # 验证数据
    if collector.validate_data(today):
        logger.info(f"Data validation passed for {today}")
    else:
        logger.warning(f"Data validation failed for {today}, consider re-running collection")

def run_scheduler():
    """运行定时任务"""
    # 每天15:30运行（A股收盘后）
    schedule.every().day.at("15:30").do(collect_daily)
    
    logger.info("Scheduler started, waiting for scheduled tasks...")
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    # 创建日志目录
    os.makedirs("logs", exist_ok=True)
    
    parser = argparse.ArgumentParser(description="A股数据采集系统")
    parser.add_argument("--history", action="store_true", help="采集历史数据")
    parser.add_argument("--daily", action="store_true", help="采集当日数据")
    parser.add_argument("--scheduler", action="store_true", help="启动定时任务")
    
    args = parser.parse_args()
    
    if args.history:
        collect_history()
    elif args.daily:
        collect_daily()
    elif args.scheduler:
        run_scheduler()
    else:
        parser.print_help()