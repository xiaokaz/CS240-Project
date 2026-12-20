# RaBitQ 一位向量量化与图像近邻检索

**先打开 Report.pdf，再双击 RaBitQ-Demo.exe。** 演示适用于 Windows x64，无需网络或另装 Python。完整压缩包保留了原论文、算法、数据、实验原始记录和报告生成脚本。

## 90 秒演示

1. 保持默认查询 203、4 簇、固定候选数 50。第一行给出全库精确结果。下面两行按编号与第一行匹配，5 个命中变为 10 个。换成候选数 10，观察重排只能改变顺序。
2. 恢复 50 条，把探测簇数降至 1。真实近邻只有 3 个落在扫描范围内。增加候选数也无法挽回其余 7 个。
3. 恢复 4 簇，依次切换一次筛选和分块筛选，再改变误差系数。观察原向量读取量。点击随机一张，检查单例结论能否推广。完整统计见报告第 4 至 6 页。

## 运行与复查

从本目录运行。实验使用 64 位 Python 3.12.10。推荐用独立虚拟环境。图形界面需要 Python 的 Tk 组件，命令行实验无需 Tk。若已装对应 NumPy，可以直接运行脚本。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe benchmark.py --out my_results
.\.venv\Scripts\python.exe compare.py --out my_results
~~~

- **rabitq.py** 的 rotation、Index.build、Index.scan 和 rerank 依次对应随机正交旋转、聚类建码、估计距离、候选重排。top 用原始编号打破平局。
- **benchmark.py** 在两组数据上各跑 29 种配置，包含 3 个旋转种子，另做 4,000 次固定向量对旋转实验。计时包含 Top-k。主实验每个配置连续跑完一组查询。小库计时容易受系统负载影响。
- **compare.py** 固定分簇，在每个查询内随机排列 IVF-Flat、RaBitQ 和全库精确搜索的先后顺序。只能在同一计时方案内比较延迟。
- **example.py** 重算第 1 页真实样本编号，覆盖 results/example.json。查询及库编号均从零开始，读取数据时去掉末列类别。
- **report.py** 用随包 results 表格和据此写出的分析生成七页报告，依赖 Windows 等线、Consolas 和 reportlab 4.4.10。重跑前备份 Report.pdf。换数据后需同步改动正文、图例及结论。脚本不会自动撰写分析。
- **build_demo.py** 通过 PyInstaller 6.22.3 重新生成单文件程序，覆盖同名 exe。只在需要重建时运行。如需编辑报告或重新打包，在对应环境中安装可选依赖。

~~~powershell
.\.venv\Scripts\python.exe -m pip install reportlab==4.4.10 pyinstaller==6.22.3
.\.venv\Scripts\python.exe report.py
.\.venv\Scripts\python.exe build_demo.py
~~~

## 怎样读 results

| 文件 | 口径 |
|---|---|
| digits_summary.csv 与 clusters_summary.csv | 真实图像和合成向量的汇总。recall 为平均命中比例，sd 为三个旋转均值的样本标准差，ceiling 为扫描范围覆盖率。p50 和 p95 单位为毫秒 |
| 两份对应的 queries.csv | 每行一个配置、种子和查询。hits 是命中数，covered 为扫描集合中的真近邻数，reads 为计算精确距离的原向量数，ms 是单次耗时。mae、bias、negative 针对已扫描集合，比较平方距离。不同扫描范围的 MAE 不能直接作消融对照 |
| 两份 builds.csv | 各索引构建耗时和数组字节数。index 列未加 8192 字节共享符号表，也不含原向量或临时数组 |
| paired_queries.csv 与 paired_summary.csv | 第 6 页额外的三方法对照，按 seed 和 qid 配对。flat 是同簇精确扫描，coded 是 4 簇重排 50 条，full 是全库搜索 |
| rotations.csv 与 environment.json | 固定内积 0.6 的估计误差与实验环境 |

P4-L50 代表探测 4 簇并重排 50 条，L0 代表纯粗排。Q4-100 代表 4 簇、4 位查询并重排 100 条。Once 和 Block 后的数字为误差系数。两者仅适用于未量化的查询。Block 每 64 个初筛幸存点更新第十名阈值。具体数值见报告，所有参数扫描均为探索性比较，未做独立调参集上的最优性验证。

## 论文、数据与贡献边界

- Jianyang Gao and Cheng Long. [RaBitQ: Quantizing High-Dimensional Vectors with a Theoretical Error Bound for Approximate Nearest Neighbor Search](https://doi.org/10.1145/3654970). Proc. ACM Manag. Data 2(3), Article 167. SIGMOD 2024。随包 PDF 是[作者公开全文](https://arxiv.org/abs/2405.12497)。[CCF 数据库方向目录](https://www.ccf.org.cn/Academic_Evaluation/DM_CS/)将 SIGMOD 列为 A 类。课程关联包括随机化算法、近似计算、选择问题和复杂度分析。
- E. Alpaydin & C. Kaynak (1998). [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49). UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。data 下保留 UCI 原始训练、测试与说明文件。演示按每行前 64 个数重绘灰度图。
- 依据论文公式独立编写 NumPy 参考实现，未复制作者仓库代码。随机旋转、比值校正、IVF、随机舍入、概率误差界及阈值筛选归原论文或既有方法。课程扩展是字节查表实现、按 64 条更新的工程变体、同簇对照与可视化诊断，不主张首创。未复现原文的 SIMD FastScan 和大规模性能。
- 本版本由 Codex 协助生成代码、执行实验、整理图表和起草报告。没有把生成内容记作五名同学已完成的贡献。请依据课程规定独立理解、改写和复核，保留实际工作证据和必要的 AI 使用声明。分工与时间见 TEAM.md。
