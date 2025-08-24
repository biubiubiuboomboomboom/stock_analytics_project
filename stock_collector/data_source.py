import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
from loguru import logger
import config

class TushareAPI:
    def __init__(self):
        # 设置Tushare API Token
        ts.set_token(config.TUSHARE_TOKEN)
        self.pro = ts.pro_api()
        logger.info("Tushare API initialized")
    
    def get_stock_list(self):
        """获取A股股票列表"""
        try:
            # 获取主板股票列表
            df_sse = self.pro.stock_basic(exchange='SSE', list_status='L', 
                                          fields='ts_code,symbol,name,area,industry,list_date')
            df_szse = self.pro.stock_basic(exchange='SZSE', list_status='L', 
                                           fields='ts_code,symbol,name,area,industry,list_date')
            
            # 合并上交所和深交所的股票
            df = pd.concat([df_sse, df_szse])
            logger.info(f"Got {len(df)} stocks from Tushare")
            return df
        except Exception as e:
            logger.error(f"Failed to get stock list: {e}")
            raise
    
    def get_daily_data(self, ts_code, start_date, end_date):
        """获取单个股票的日线数据"""
        try:
            df = self.pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            
            # 添加额外的指标数据
            if not df.empty:
                # 获取换手率等指标
                df_basic = self.pro.daily_basic(ts_code=ts_code, start_date=start_date, end_date=end_date,
                                               fields='ts_code,trade_date,turnover_rate,turnover_rate_f,volume_ratio')
                
                # 合并基本数据和指标数据
                if not df_basic.empty:
                    df = pd.merge(df, df_basic, on=['ts_code', 'trade_date'], how='left')
            
            # 计算涨跌额
            if 'pre_close' in df.columns and 'close' in df.columns:
                df['change'] = df['close'] - df['pre_close']
            
            logger.info(f"Got {len(df)} daily records for {ts_code} from {start_date} to {end_date}")
            return df
        except Exception as e:
            logger.error(f"Failed to get daily data for {ts_code}: {e}")
            # 返回空DataFrame而不是抛出异常，允许程序继续运行
            return pd.DataFrame()
    
    def get_history_data(self, ts_code, years=5):
        """获取单个股票的历史数据"""
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=365 * years)).strftime('%Y%m%d')
        return self.get_daily_data(ts_code, start_date, end_date)
    
    def get_latest_trade_date(self):
        """获取最新交易日期"""
        try:
            df = self.pro.trade_cal(exchange='SSE', is_open=1, 
                                    start_date=(datetime.now() - timedelta(days=10)).strftime('%Y%m%d'),
                                    end_date=datetime.now().strftime('%Y%m%d'))
            if not df.empty:
                return df['cal_date'].iloc[-1]
            return None
        except Exception as e:
            logger.error(f"Failed to get latest trade date: {e}")
            return None