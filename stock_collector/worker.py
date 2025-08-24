import schedule
import time
from datetime import datetime
import argparse
from loguru import logger
import sys
import os
import signal
from collector import StockDataCollector

# 配置日志
os.makedirs("logs", exist_ok=True)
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

class StockDataWorker:
    def __init__(self):
        self.collector = StockDataCollector()
        self.running = True
        # 注册信号处理
        signal.signal(signal.SIGINT, self.handle_exit)
        signal.signal(signal.SIGTERM, self.handle_exit)
        logger.info("Stock Data Worker initialized")
    
    def handle_exit(self, signum, frame):
        """处理退出信号"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def collect_daily(self):
        """采集每日数据"""
        try:
            # 检查是否是交易日
            latest_trade_date = self.collector.api.get_latest_trade_date()
            
            if not latest_trade_date:
                logger.warning("Failed to get latest trade date, skipping daily collection")
                return
                
            today = datetime.now().strftime('%Y%m%d')
            if latest_trade_date != today:
                logger.info(f"Today {today} is not a trading day, latest trading day is {latest_trade_date}")
                return
                
            logger.info(f"Starting daily collection for {today}")
            self.collector.collect_daily_data()
            
            # 验证数据
            if self.collector.validate_data(today):
                logger.info(f"Data validation passed for {today}")
            else:
                logger.warning(f"Data validation failed for {today}, will retry in next cycle")
        except Exception as e:
            logger.error(f"Error in daily collection: {e}")
    
    def collect_history(self):
        """采集历史数据"""
        try:
            logger.info("Starting historical data collection")
            self.collector.collect_history_data()
            logger.info("Historical data collection completed")
        except Exception as e:
            logger.error(f"Error in history collection: {e}")
    
    def setup_schedule(self):
        """设置定时任务"""
        # 每天15:30运行（A股收盘后）
        schedule.every().day.at("15:30").do(self.collect_daily)
        
        # 每周日凌晨2:00运行历史数据更新（补充可能缺失的数据）
        schedule.every().sunday.at("02:00").do(self.collect_history)
        
        logger.info("Scheduled tasks setup completed")
    
    def run(self, initial_history=False):
        """运行worker"""
        logger.info("Stock Data Worker starting...")
        
        # 设置定时任务
        self.setup_schedule()
        
        # 是否在启动时采集历史数据
        if initial_history:
            logger.info("Performing initial historical data collection")
            self.collect_history()
        
        # 启动时检查是否需要采集当天数据
        self.collect_daily()
        
        logger.info("Worker running, press Ctrl+C to exit")
        
        # 主循环
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                # 继续运行，不中断服务
        
        logger.info("Worker shutting down")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="A股数据采集Worker")
    parser.add_argument("--history", action="store_true", help="在启动时采集历史数据")
    
    args = parser.parse_args()
    
    worker = StockDataWorker()
    worker.run(initial_history=args.history)