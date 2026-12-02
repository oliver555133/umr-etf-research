# ETF UMR Research

**从动量与反转的统一信号，到可运行的 ETF 基线研究。**

ETF UMR Research 是将 UMR 风险加权思想用于 A 股 ETF 的 V1 研究实现。公开内容包括五组因子、动态研究母池、下一交易日执行、成本账本与横截面评价。项目面向量化研究学习、代码评审和方法扩展。

[English overview](README.en.md) · [快速运行](#快速运行) · [数据接口](docs/DATA_CONTRACT.md) · [历史研究结果](docs/RESULTS.md) · [研究方法](docs/METHODOLOGY.md)

## 研究问题与发现

传统动量把历史上涨都视为同类信息。UMR 根据当日相对风险水平，对历史超额收益赋予不同方向与权重：低风险日偏向动量，高风险日偏向反转。本项目以真实波动 TR 为风险代理，将这套思想应用于 ETF 截面排序。

V1 历史研究中，TR-UMR120 与 MOM20 的年化收益接近，前者的历史波动与最大回撤更低。**值得研究的是风险收益结构的差异，而不只是累计收益的高低。**

| 原 V1 历史方案 | 年化收益 | 年化波动 | Sharpe（RF=0） | 最大回撤 |
|---|---:|---:|---:|---:|
| TR-UMR120 | **7.16%** | **18.97%** | **0.459** | **-35.53%** |
| MOM20 | 6.97% | 27.49% | 0.383 | -52.06% |
| TR-UMR60 | 5.01% | 19.61% | 0.348 | -41.72% |

历史区间：2016-10-31 至 2026-09-30。上表来自原 V1 历史研究账本；随库提供的独立实现使用轻量研究账本与合成示例，运行结果对应所输入的数据。完整五组结果、指标定义及实现范围见[结果说明](docs/RESULTS.md)。

![Original V1 historical research comparison](docs/assets/v1_historical.png)

## 快速运行

需要 Python 3.12。建议在独立环境中安装；项目运行无需行情账号、API Key 或其他本地项目。

```bash
python -m venv .venv
```

Windows PowerShell 激活：`.\.venv\Scripts\Activate.ps1`；macOS / Linux 激活：`source .venv/bin/activate`。

```bash
python -m pip install -r requirements.txt
python -m umr_v1 demo --out runs/demo
python -m unittest discover -s tests -v
```

已有 Conda 时也可以使用：

```bash
conda env create -f environment.yml
conda activate umr-v1-public
python -m umr_v1 demo --out runs/demo
```

`umr_v1/resources/example/` 包含固定种子生成的合成数据，演示上市时点、同暴露 ETF 去重、因子计算、月频选品与次日执行。**示例用于验证代码流程，不能作为真实投资业绩。** 输出目录需要新建或为空；重复运行可换用 `runs/demo-2`。

示例数据和配置同时包含在安装包中。如果希望离开源码目录也能运行，先执行 `python -m pip install .`，之后可在其他目录使用 `python -m umr_v1 demo --out runs/demo` 或 `umr-v1 demo --out runs/demo`。

运行后查看 `runs/demo/report.md`、`comparison.png`、`metrics.csv`、`rank_ic.csv` 及各因子的持仓和交易账本。

![Synthetic demonstration](docs/assets/demo.png)

## 换成自己的数据

准备四份 UTF-8 CSV：

| 文件 | 用途 | 必需字段 |
|---|---|---|
| `calendar.csv` | 实际交易日历，含预热期 | `date` |
| `prices.csv` | ETF 未复权日线、复权因子与可交易状态 | `date,symbol,open,high,low,close,pre_close,adj_factor,amount,tradable` |
| `instruments.csv` | 生命周期与跟踪暴露分组 | `symbol,group,list_date,delist_date` |
| `benchmark.csv` | 计算超额收益所用的市场指数 | `date,close` |

```bash
python -m umr_v1 run --data YOUR_DATA_FOLDER --out runs/my-research
```

不传配置时，默认在输入日历首日一年后开始评价。可复制 `umr_v1/resources/v1.json` 为自己的配置，再通过 `--config my_config.json` 指定；使用真实数据时请修改 `evaluation_start`，不要直接沿用示例起始日。

`amount` 使用统一货币单位；`adj_factor` 为正的总收益复权因子，跨期收益由 `close × adj_factor` 计算。停牌需提供有效估值和 `tradable=0`；数据缺失不自动补齐。详细字段、时间约定和接入示例见[数据契约](docs/DATA_CONTRACT.md)。

## 实现内容

```mermaid
flowchart LR
    A[交易日历与 ETF 数据] --> B[生命周期与同暴露去重]
    B --> C[MOM20 REV20 TR-UMR]
    C --> D[月末截面排序]
    D --> E[下一交易日开盘研究账本]
    E --> F[净值 成本 回撤 RankIC]
```

- **五组对照**：MOM20、REV20、TR-UMR20 / 60 / 120；保留负分排名，不加入额外择时规则。
- **统一比较样本**：公开实现对五个因子采用共同有效候选集，避免把因子窗口可用性误当成排序增量。
- **时序约束**：收盘后形成信号，下一交易日开盘按可交易状态执行；检验未来数据变化不影响历史因子。
- **可解释账本**：记录成本、现金、仓位、成交和组合净值；没有可用候选时保留现金，不借款。
- **独立运行**：仅依赖 NumPy、pandas、Matplotlib；输入与输出显式传入，附配置和输入摘要。

公开账本使用可分割的复权总收益研究单位与线性单边成本，不模拟整手、最低佣金、独立分红应收和盘口冲击。它保留 V1 基础研究方法，适合作为可扩展起点；原历史结果采用的完整执行引擎不随库分发。[账本说明](docs/METHODOLOGY.md#回测与评价)

## 后续私有研究摘要

在 V1 基础研究后，作者继续开展了 ETF 策略与风险配置研究。以下仅展示历史研究摘要，增强版本的源码、参数、信号和持仓不在本仓库发布。

| 历史研究版本 | 累计收益 | 年化收益 | Sharpe（RF=0） | 最大回撤 |
|---|---:|---:|---:|---:|
| 原 V1：TR-UMR120 | 93.81% | 7.16% | 0.459 | -35.53% |
| 私有增强版 | **139.55%** | **9.56%** | **0.943** | **-23.12%** |

两行均为 2016-10-31 至 2026-09-30 的历史含成本研究结果。研究版本的资产范围、组合构建与执行设置存在差异，因此不能把表中差值归因于某一个模块，也不是同风险水平下的 Alpha 检验。公开代码与示例不复现私有增强版收益。详见[收益来源与比较口径](docs/RESULTS.md#收益来源与比较口径)。

## 可继续研究的方向

1. **排序增量**：统一可用样本，比较 UMR 与同窗口动量；检查多头收益是否只来自市场暴露。
2. **时间稳定性**：固定训练与评价规则，观察滚动阶段、市场状态和产品批次下的表现。
3. **执行与容量**：加入真实整手、最低佣金、参与率与冲击成本，判断账面收益是否可实现。
4. **暴露与相关性**：研究同类 ETF 去重、行业集中和相关性约束带来的风险变化。
5. **信号解释**：分解不同风险状态下的历史收益贡献，检验是否由少数极端日期驱动。

这些是供独立探索的问题，不代表已经验证的收益改进，也不构成私有实现路线图。

## 目录

```text
umr_v1/             独立因子、数据校验、回测与运行入口
umr_v1/resources/   随源码和安装包分发的公开配置与合成数据
docs/               方法、数据契约、结果与图表
tests/              时序、公式、交易成本、随机资金守恒及异常输入检查
scripts/            合成数据生成与发布文件检查
.github/workflows/  Windows / Linux 检查配置
```

## 方法来源与使用许可

方法参考东方证券杨怡玲《UMR2.0——风险溢价视角下的动量反转统一框架再升级》（2023-07-13，因子选股系列之九十四）。本项目为 ETF 基础研究实现，并非原报告全部事件修正、中性化和复合方法的完整复现。[原报告公开链接](https://bigdata-s3.wmcloud.com/researchreport/2023-07/f39c6bc4c84212a543fcff9adf22f976.pdf)

源码采用[研究评估许可](LICENSE)，允许个人非商业学习、研究和本地修改运行；商业使用及额外分发需取得授权。第三方依赖与报告保留各自权利。本项目属于 source-available 研究展示，未使用宽松开源许可证。

欢迎通过 Issues 提交可复现的问题、数据适配建议与方法讨论。历史和合成结果不代表未来收益。
