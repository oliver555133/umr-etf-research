# GitHub 发布与展示指南

本项目先交作者审阅，不自动发布。发布目录采用独立 Git，不继承原研究仓库的提交历史。

## 名称与首页

建议仓库名：`umr-etf-research`。

建议 Description：`A reproducible ETF momentum-reversal research baseline with next-session execution and cost-aware evaluation.`

建议 Topics：`quantitative-finance`、`etf`、`factor-investing`、`momentum`、`backtesting`、`python`、`research`。名称、介绍和标签与实际内容一致，不添加未实现的机器学习或高频标签。

首页顺序：研究问题与发现 → 可读图表 → 三条运行命令 → 数据接口 → 实现边界 → 私有研究摘要 → 后续研究方向。先让读者知道项目有什么用，再看技术细节。不要以私有版收益作为公开示例的承诺。

GitHub 的 README 会直接显示在仓库首页，Topics 用于按主题发现项目，Social preview 用于改善链接分享时的呈现。它们有助于理解和传播，不能保证涨星速度。

## 发布前检查

```bash
python -m unittest discover -s tests -v
python -m umr_v1 demo --out runs/pre-release
python scripts/release_check.py
```

查看报告、图表和 `git diff --cached`，确认只包含公开清单。`.review/` 是本机审查记录，不上传；`runs/` 为用户运行结果，不上传；`.gitignore` 不能清除已经提交过的文件或历史。

本目录目前使用保守的研究评估许可。它有利于明确商业使用边界，但不属于宽松开源，部分使用者会因此减少采用。若作者更重视自由复用与社区贡献，可在理解授权范围后另行选择标准许可证；公开前应确定最终选择。

## 第一次上传

1. 在 GitHub 创建空仓库，先选 Private 便于预览；名称用上述建议或作者自行命名。不要让网页额外初始化 README、LICENSE 或 .gitignore。
2. 在本目录打开终端，确认 `git rev-parse --show-toplevel` 就是当前发布目录。
3. 配置自己的提交身份。邮箱可使用 GitHub 提供的 noreply 地址，避免暴露私人邮箱。
4. 本目录已初始化独立 Git 后，手动执行以下命令。`YOUR_ACCOUNT` 必须替换成自己的账号。

```bash
git add README.md README.en.md LICENSE requirements.txt environment.yml pyproject.toml demo.py .gitignore release_manifest.json umr_v1 docs scripts tests .github
git diff --cached --stat
git diff --cached
git commit -m "Release standalone ETF UMR V1 research baseline"
git remote add origin https://github.com/YOUR_ACCOUNT/umr-etf-research.git
git push -u origin main
```

GitHub 身份认证按网页或 Git Credential Manager 提示完成，不把访问令牌写进代码或远程地址。网页上传也可用，但本地 Git 更方便审查变更与维护版本。

5. 在网页检查 README 图片、链接、文件清单与 Actions；确认后再把仓库改为 Public。首次发布可创建 `v0.1.2` Release，说明公开范围和已知执行简化。
6. 在个人 Profile 置顶该仓库，简历项目旁链接到 README；分享时用一个具体研究发现和一张可读图，说明如何运行。

## 提高被发现与收藏的机会

没有可靠的快速涨星保证。对研究作品更有帮助的是：安装少、入口短、示例可运行、数据契约明确、结果口径清楚、问题反馈能复现。

可用V1与动量的风险收益比较写一篇方法复盘，链接到代码；在允许项目分享的量化或 Python 社区介绍具体问题，按社区规则发布。不要刷星、重复广告或用私有业绩诱导读者以为公开代码能直接获利。

## 参考

- [GitHub README 官方说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- [GitHub Topics 官方说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics)
- [GitHub 分享预览图说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview)
- [向 GitHub 添加本地代码](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [仓库许可证说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
- [Backtesting.py README](https://github.com/kernc/backtesting.py/blob/master/README.md)：参考其安装、最小示例和输出展示结构；本项目未复制其代码。
