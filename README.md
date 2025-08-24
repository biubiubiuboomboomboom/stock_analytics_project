# A股数据采集系统

这是一个用于采集A股主板（深、沪市）数据的系统，支持历史数据采集和每日数据更新，数据存储在ClickHouse数据库中。

## 功能特点

- 采集A股主板（深、沪市）的每日交易数据
- 支持采集历史5年的日K数据
- 自动定时更新最新交易数据
- 数据存储在高性能的ClickHouse数据库中
- 支持Docker部署，便于维护和扩展

## 部署步骤

### 前提条件

- 安装 [Docker](https://www.docker.com/get-started)
- 安装 [Docker Compose](https://docs.docker.com/compose/install/)
- 获取 [Tushare API Token](https://tushare.pro/register?reg=238)

### 部署流程

1. 克隆代码仓库
```bash
git clone <repository-url>
cd StockDatas
```

2. 配置环境变量和密钥
```bash
# 复制环境变量模板
cp .env.example .env

# 创建密钥目录（如果不存在）
mkdir -p secrets

# 安全地存储Tushare API Token
echo "your_tushare_token_here" > secrets/tushare_token
chmod 600 secrets/tushare_token

# 安全地存储ClickHouse密码（如果有）
echo "your_clickhouse_password" > secrets/clickhouse_password
chmod 600 secrets/clickhouse_password
```

**注意**: 敏感信息（如API Token和密码）存储在单独的密钥文件中，而不是环境变量文件中，这样可以：
- 避免敏感信息被意外提交到代码仓库
- 支持更严格的文件权限控制
- 便于密钥轮换和管理

3. 启动服务
```bash
docker-compose up -d
```

4. 查看日志
```bash
docker-compose logs -f stock-worker
```

### 初始化历史数据

如果需要在启动时采集历史数据，可以使用以下命令：

```bash
docker-compose run --rm stock-worker python worker.py --history
```

## 数据库访问

ClickHouse数据库暴露了以下端口：

- HTTP接口：8123
- 原生接口：9000

您可以使用ClickHouse客户端或其他工具连接数据库：

```bash
clickhouse-client --host=localhost --port=9000 --user=default
```

## 数据表结构

主要数据表为`daily_bars`，包含以下字段：

- `ts_code`: 股票代码，例如 000001.SZ
- `trade_date`: 交易日期
- `open`: 开盘价
- `high`: 最高价
- `low`: 最低价
- `close`: 收盘价
- `pre_close`: 昨日收盘价
- `change`: 涨跌额
- `pct_chg`: 涨跌幅
- `vol`: 成交量(手)
- `amount`: 成交额(千元)
- `turnover_rate`: 换手率(%)
- `turnover_rate_f`: 流通换手率(%)
- `volume_ratio`: 量比
- `data_source`: 数据来源
- `update_time`: 记录更新时间

## 维护与管理

### 停止服务
```bash
docker-compose down
```

### 重启服务
```bash
docker-compose restart
```

### 查看容器状态
```bash
docker-compose ps
```

### 数据备份
ClickHouse数据存储在Docker卷中，可以使用以下命令备份数据：
```bash
docker run --rm -v clickhouse-data:/data -v $(pwd)/backup:/backup alpine tar -czvf /backup/clickhouse-data-$(date +%Y%m%d).tar.gz /data
```

## 故障排除

1. 如果遇到连接ClickHouse失败的问题，请检查环境变量配置是否正确。
2. 如果数据采集失败，请检查Tushare API Token是否有效。
3. 如果需要查看详细日志，可以调整LOG_LEVEL环境变量为DEBUG。