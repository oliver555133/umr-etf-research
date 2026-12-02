# 数据接口与接入说明

运行入口只读取指定目录中的 CSV，不下载数据，不依赖数据供应商 SDK。用户可使用自己合法取得的 ETF 与指数日线；不会自动调用其他项目。

## 文件与字段

全部文件使用 UTF-8，日期为 `YYYY-MM-DD`，代码为字符串，收益和成本内部采用小数。数据覆盖必须包含计算与上市资格所需预热期。

### calendar.csv

| 字段 | 类型 | 要求 |
|---|---|---|
| date | 日期 | 唯一、升序、实际市场开市日，不加入周末和休市日 |

示例：

```csv
date
2020-01-02
2020-01-03
2020-01-06
```

随库合成数据使用普通工作日日历，仅用于程序演示，不能代替交易所日历。

### prices.csv

一行代表一个 ETF 的一个交易日，主键为 `date,symbol`。

| 字段 | 类型 | 含义 |
|---|---|---|
| date | 日期 | 属于 calendar.csv |
| symbol | 字符串 | 与 instruments.csv 一致 |
| open / high / low / close | 正数 | 同一货币单位的未复权日线，单位通常为元/份 |
| pre_close | 正数 | 数据提供方的未复权前收盘参考价，供 TR 使用；应核对除权日口径 |
| adj_factor | 正数 | 总收益复权乘数，调整后收盘 = close × adj_factor |
| amount | 非负数 | 当日成交额，全部 ETF 使用同一货币单位；用于分组代表选择 |
| tradable | 0 或 1 | 当日研究账本允许交易的状态，不能用未来日期状态回填 |

```csv
date,symbol,open,high,low,close,pre_close,adj_factor,amount,tradable
2020-01-02,ETF_A,1.00,1.03,0.99,1.02,1.00,1.0,25000000,1
```

本实现只接受有限、有效的已提供 OHLC；缺失行在计算时留作缺失，不前填。停牌日需提供合法估值参考价并设置 `tradable=0`；持有期间缺少有效估值时程序失败，不能把故障默认为收益不变。

复权乘数必须与未复权 OHLC、收益口径一致。未分红且未发生份额变化的合成示例取 1。真实研究若取 1，就会丢失分红和份额变化对跨期收益的影响。不要同时把已复权价格填入 OHLC 又乘同一复权因子。

研究成交参考使用 `open × adj_factor` 的复权单位，持有单位是研究单位，不是可下单的原始基金份额。该设计用于简化总收益研究，不宣称真实分红现金账本或券商撮合复现。

### instruments.csv

| 字段 | 类型 | 含义 |
|---|---|---|
| symbol | 唯一字符串 | 产品标识，包含历史退市产品 |
| group | 非空字符串 | 跟踪暴露分组；同组只保留当时流动性代表 |
| list_date | 日期 | 上市日期 |
| delist_date | 日期或空 | 退市生效日；该日起不再进入母池 |

```csv
symbol,group,list_date,delist_date
ETF_A,INDEX_A,2015-01-01,
ETF_B,INDEX_A,2016-02-01,2022-06-01
```

研究范围由输入产品决定。按 V1 口径请只输入 A 股股票 ETF，并包含研究区间内的历史产品。不要用今天仍存续的名单倒推过去。`group` 应反映研究时点的跟踪暴露；本版接受单段稳定分组，发生跟踪指数变更时需先按有效期拆分标识，或扩展适配器支持历史分组。

退市前的持仓需要有效交易及估值记录；强制清算事件未在轻量账本中实现。需要覆盖此类产品时先扩展事件处理，不能直接删除产品来假装已处理退市。

### benchmark.csv

| 字段 | 类型 | 含义 |
|---|---|---|
| date | 日期 | 与整个 calendar.csv 完整对应 |
| close | 正数 | 市场指数收盘价 |

V1 历史研究使用中证1000作为信号的市场收益参照，沪深300用于额外对照。公开入口接受一条用户指定的市场序列；更换时应同步记录指数身份和价格/全收益类型。

## 可用时间与样本

- 当日完整 OHLC、成交额用于收盘后决策，不允许在当日开盘执行。
- 月末按输入交易日历确定，信号于下一个交易日开盘执行；最后一天的无执行机会信号不下单。
- 默认上市满一个自然年，过去一年已提供行情覆盖率至少 98%；覆盖不足不入池。
- 同组代表使用信号日前含当日的近20个已提供观测的成交额中位数选取，平局按代码排序。默认资格覆盖门槛另外检查。
- 五组公开比较采用共同有效候选集，缺失长窗口不能用较短窗口代替。
- 动态分组与可交易状态应由用户的时点正确数据提供；接口校验不等于自动证明数据无前视。

## 接入与单位转换示例

下面仅演示字段映射；原表必须已经按历史时点准备好。

```python
from pathlib import Path
import pandas as pd

source = pd.read_csv('provider_daily.csv', dtype={'code': str})
bars = source.rename(columns={'trade_date': 'date', 'code': 'symbol'})
bars['date'] = pd.to_datetime(bars['date'], format='%Y%m%d').dt.strftime('%Y-%m-%d')
bars['amount'] = bars['amount'] * 1000  # 仅当原供应商单位是千元时使用
target = Path('my_data')
target.mkdir(exist_ok=True)
columns = ['date','symbol','open','high','low','close','pre_close',
           'adj_factor','amount','tradable']
bars[columns].to_csv(target/'prices.csv', index=False)
```

另准备其余三份文件，确认复权类型、交易日历和历史产品范围后运行：

```bash
python -m umr_v1 run --data my_data --out runs/my-data
```

使用自己的数据可能得到不同结果，运行清单会保存配置与四份输入文件的摘要，便于比较同一次研究的输入是否一致。
