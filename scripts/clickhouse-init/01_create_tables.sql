-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS stock_data;

-- 使用数据库
USE stock_data;

-- 创建日K线数据表
CREATE TABLE IF NOT EXISTS daily_bars 
(
    `ts_code` String COMMENT '股票代码，e.g. 000001.SZ', 
    `trade_date` Date COMMENT '交易日期', 
    `open` Nullable(Float32) COMMENT '开盘价', 
    `high` Nullable(Float32) COMMENT '最高价', 
    `low` Nullable(Float32) COMMENT '最低价', 
    `close` Nullable(Float32) COMMENT '收盘价', 
    `pre_close` Nullable(Float32) COMMENT '昨日收盘价', 
    `change` Nullable(Float32) COMMENT '涨跌额 (close - pre_close)', 
    `pct_chg` Nullable(Float32) COMMENT '涨跌幅 ((close / pre_close) - 1) * 100', 
    `vol` Nullable(Float32) COMMENT '成交量(手)', 
    `amount` Nullable(Float32) COMMENT '成交额(千元)', 
    
    -- 以下是一些常用的衍生字段，可根据需要添加或删除 
    `turnover_rate` Nullable(Float32) COMMENT '换手率(%)', 
    `turnover_rate_f` Nullable(Float32) COMMENT '流通换手率(%)', 
    `volume_ratio` Nullable(Float32) COMMENT '量比', 
    
    -- 元数据和管理字段 
    `data_source` String DEFAULT 'tushare' COMMENT '数据来源', 
    `update_time` DateTime DEFAULT now() COMMENT '本记录更新时间' 
) 
ENGINE = MergeTree() 
PARTITION BY toYYYYMM(trade_date) 
ORDER BY (ts_code, trade_date) 
SETTINGS index_granularity = 8192;