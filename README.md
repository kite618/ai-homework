# KG-MHQA：知识图谱多跳问答的混合推理路径搜索系统

面向知识图谱多跳问答（Multi-hop KGQA）的课程设计项目：在 MetaQA（WikiMovies）知识图谱上，融合
**A\* 启发式搜索、蒙特卡洛树搜索（MCTS）与遗传算法**，配合**关系意图匹配打分器**、**答案类型一致性约束**
和**小样本 Platt 校准**，输出带证据路径的答案，并提供一个可直接运行的 Web 演示系统。

- 作者：方泽才（华南农业大学 数学与信息学院）
- 学号：202425310306
- 课程：《人工智能》期末课程论文

![demo](docs/img/demo_ui.png)

> 演示系统界面：输入问题后给出答案、置信度、证据路径与候选列表。

## 方法概览

```
问题 → 实体链接 → 意图词抽取 / 期望答案类型推断
     → A*  /  MCTS  /  遗传算法（关系序列进化）
     → 关系意图最优匹配 + 答案类型一致性打分
     → 共识投票集成 + 小样本 Platt 校准
     → 答案 + 证据路径 + 置信度
```

核心设计：

1. **关系意图匹配**：把关系名拆成触发词（`starred` → `starred_actors`），对路径的每条边与问题意图词做
   一对一最优匹配；无法匹配新词的边允许复用但乘折扣系数（一般 0.7，含 share/same/co-stars 等共享语义时 0.95）。
2. **答案类型一致性**：从图谱关系模式自动归纳类型本体（director / writer / actor / year / genre / language / tag），
   取距离疑问词 `who` 最近的角色词作为期望类型，一致加分、冲突减分。
3. **混合搜索**：A* 用意图得分做启发；MCTS 用 UCB1 + 偏置 rollout 评估；遗传算法在关系序列空间做交叉变异，
   仅在严格更优时替换当前最优，保证集成单调。
4. **校准**：dev 集 120 题拟合 Platt 校准，输出 ECE / Brier / 高置信错误率。

## 实验结果

MetaQA 三个子集各抽取 600 条测试（固定随机种子），指标为 Hits@1（%）：

| 配置 | 1-hop | 2-hop | 3-hop | 平均 | 耗时/ms |
|---|---:|---:|---:|---:|---:|
| BFS + 词重叠 | 74.0 | 51.3 | 29.8 | 51.7 | 11.4 |
| BFS + 关系匹配 | 95.0 | 99.0 | 75.7 | 89.9 | 12.3 |
| BFS + 关系匹配 + 类型 | 95.0 | 98.8 | 88.8 | 94.2 | 12.7 |
| A* + 完整打分 | 95.2 | 99.0 | 85.3 | 93.2 | 7.0 |
| MCTS + 完整打分 | 95.5 | 99.0 | 87.7 | 94.1 | 4.9 |
| A* + MCTS | 95.5 | 98.8 | 91.3 | 95.2 | 12.1 |
| **A* + MCTS + GA（本文）** | **95.5** | **98.8** | **91.3** | **95.2** | 24.1 |

详细消融与校准指标见论文与 `experiments/results/main.json`。

## 目录结构

```
kg-mhqa/
├── src/
│   ├── kg.py           # 知识图谱加载、正反邻接表
│   ├── text.py         # 分词、停用词、轻量词干、关系触发词典
│   ├── scorer.py       # 关系意图匹配 + 答案类型一致性打分
│   ├── search.py       # BFS / A* / MCTS / 遗传算法 / 集成
│   ├── calibrate.py    # Platt 校准、ECE、Brier、HCE
│   └── pipeline.py     # 端到端问答管线
├── app/
│   ├── server.py       # 标准库 HTTP 后端（/api/query, /api/stats）
│   └── static/index.html  # 单页前端，SVG 路径可视化
├── experiments/
│   ├── evaluate.py     # 消融实验
│   ├── make_figures.py # 用 Pillow 绘制图表
│   └── results/        # main.json / main.log
├── data/
│   └── download.py     # 下载 MetaQA（HuggingFace 镜像）
└── docs/
    ├── build_paper.py  # 生成论文 docx
    ├── img/            # 架构图、界面截图、实验图表
    └── 202425310306_方泽才_面向知识图谱多跳问答的混合推理路径搜索系统.docx
```

## 快速开始

环境：Python 3.10+，依赖见 `requirements.txt`（`numpy`、`scipy`、`scikit-learn`、`Pillow`、`python-docx`）。
演示系统本身只依赖 Python 标准库。

```bash
# 1. 下载 MetaQA 数据（约 12 MB）
python data/download.py

# 2. 启动演示系统，浏览器打开 http://127.0.0.1:8000
python app/server.py --port 8000
#    Windows 也可以直接双击 start_demo.bat
#    录屏可用自动演示：打开 http://127.0.0.1:8000/?autodemo=1 或点页面上的“自动演示”按钮

# 3. 复现消融实验（约 3 分钟，CPU 即可）
python -m experiments.evaluate --n 600 --dev-n 120 --out experiments/results/main.json

# 4. 重新生成图表与论文
python experiments/make_figures.py
python docs/build_paper.py
```

演示系统示例问题：

- `what year was the film [Blood Feast] released`（1-hop）
- `who directed the movies starred by [John Krasinski]`（2-hop）
- `what are the languages spoken in the movies whose actors also appear in [Raid on Rommel]`（3-hop）

## 数据来源

MetaQA（WikiMovies）由 Zhang 等人于 AAAI 2018 提出，原始仓库 <https://github.com/yuyuz/MetaQA>，
本项目通过 HuggingFace 镜像 `camazlucas/MetaQA` 获取 vanilla 文本数据。

## 引用

```bibtex
@inproceedings{zhang2018variational,
  title={Variational reasoning for question answering with knowledge graph},
  author={Zhang, Yuyu and Dai, Hanjun and Kozareva, Zornitsa and Smola, Alexander J and Song, Le},
  booktitle={Proceedings of the AAAI Conference on Artificial Intelligence},
  volume={32},
  number={1},
  year={2018}
}
```
