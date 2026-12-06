# ETF UMR Research

**ETF 动量反转研究：从风险加权选券，到宏观风险预算与跨资产配置。**

本项目围绕一个问题展开：ETF 策略的收益，究竟来自选券、择时，还是资产配置？仓库提供可独立运行的 V1 基础实现，并收录后续研究的公开版金工报告，展示模块对照、收益来源、1,000 次随机选券检验及事件修正探索。

[English](README.en.md) · [完整研究报告（中文 PDF）](docs/reports/UMR_ETF_Research_Report_ZH_v1.pdf) · [知乎解读](https://zhuanlan.zhihu.com/p/2113004828804767787) · [快速运行](#快速运行) · [数据接口](docs/DATA_CONTRACT.md)

## 当前研究主线

研究区间为 **2016-10-31 至 2026-09-30**。以下为含设定成本的历史研究结果。

| 累计收益 | 年化收益 | 最大回撤 | Sharpe（RF=0） | Calmar |
|---:|---:|---:|---:|---:|
| 151.04% | **10.09%** | **−12.71%** | **0.921** | **0.794** |

![当前研究主线的净值与回撤](docs/assets/research_performance.png)

*主线含设定成本；中证1000与沪深300为价格指数市场参照，收益差不直接等于纯 Alpha。*

### 报告回答了什么

- **风险预算的保护与代价**：跨资产框架下，加入宏观门控，年化由 8.63% 升至 10.09%，最大回撤幅度由 31.33% 降至 12.71%；同时也错过部分上涨阶段。
- **跨资产的作用取决于环境**：有门控时，跨资产使年化由 10.33% 略降至 10.09%，最大回撤幅度由 14.38% 降至 12.71%。它主要改善防守取舍，各模块增量不能机械相加。
- **盈利不等于选券有效**：1,000 条共享框架的随机选券路径年化中位数为 6.73%，95% 分位为 9.10%；主线年化为 10.09%。主线 Calmar 为 0.794，仅 4 条随机路径达到或超过该值，条件检验经验上尾 p≈0.005。
- **事件信息值得进一步研究**：事件修正探索分支年化 11.50%、最大回撤 −11.87%、Sharpe 0.978；尚未替代主线，不能把增量直接归因于某一类事件。

![随机选券的年化收益分布](docs/assets/random_selection_cagr.png)

*随机路径共享候选资格、宏观约束、组合预算和执行框架；检验对象是方向筛选与排序的联合选券规则，不是纯排序 Alpha，也不能证明没有过拟合。*

**阅读完整报告**：[《ETF 动量反转策略研究：宏观门控、跨资产配置与事件风险修正》](docs/reports/UMR_ETF_Research_Report_ZH_v1.pdf)，吴伟磊，2026-12-06，公开版，18 页。包含模块对照、资产贡献、年度分析、参数敏感性、随机检验及研究局限。PDF 为中文，英文研究摘要见 [English README](README.en.md)。

报告对应后续研究主线；下方代码保留可独立运行的 V1 基础实现。核心增强规则不随库披露。详见[结果与比较口径](docs/RESULTS.md)。

## 可运行的 V1 基础实现

UMR 根据当日相对风险水平，对历史超额收益赋予不同方向与权重：低风险日偏向动量，高风险日偏向反转。本项目以真实波动 TR 为风险代理，将这套思想应用于 ETF 截面排序。

| 原 V1 历史方案 | 年化收益 | 年化波动 | Sharpe（RF=0） | 最大回撤 |
|---|---:|---:|---:|---:|
| TR-UMR120 | **7.16%** | **18.97%** | **0.459** | **−35.53%** |
| MOM20 | 6.97% | 27.49% | 0.383 | −52.06% |
| TR-UMR60 | 5.01% | 19.61% | 0.348 | −41.72% |

区间同上。V1 较长窗口 UMR 与短期动量年化接近、波动和回撤更低，但比较同时包含窗口差异。原历史汇总与合成运行示例分别记录，完整五组结果见[结果说明](docs/RESULTS.md)。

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
docs/reports/       公开版金工研究报告（PDF）
tests/              时序、公式、交易成本、随机资金守恒及异常输入检查
scripts/            合成数据生成与发布文件检查
.github/workflows/  Windows / Linux 检查配置
```

## 方法来源与使用许可

方法参考东方证券杨怡玲《UMR2.0——风险溢价视角下的动量反转统一框架再升级》（2023-07-13，因子选股系列之九十四）。本项目为 ETF 基础研究实现，并非原报告全部事件修正、中性化和复合方法的完整复现。[原报告公开链接](https://bigdata-s3.wmcloud.com/researchreport/2023-07/f39c6bc4c84212a543fcff9adf22f976.pdf)

源码采用[研究评估许可](LICENSE)，允许个人非商业学习、研究和本地修改运行；商业使用及额外分发需取得授权。第三方依赖与报告保留各自权利。本项目属于 source-available 研究展示，未使用宽松开源许可证。

欢迎通过 Issues 提交可复现的问题、数据适配建议与方法讨论。历史和合成结果不代表未来收益。
