"""Generate the course paper (.docx) from the experiment results."""
from __future__ import annotations

import json
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT = os.path.join(ROOT, "experiments", "results", "main.json")
IMG = os.path.join(ROOT, "docs", "img")
OUT = os.path.join(ROOT, "docs",
                   "202425310306_方泽才_面向知识图谱多跳问答的混合推理路径搜索系统.docx")

GITHUB = "https://github.com/kite618/ai-homework"


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def set_font(run, name="宋体", size=10.5, bold=False, italic=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), "Times New Roman" if name == "宋体" else name)
    rfonts.set(qn("w:hAnsi"), "Times New Roman" if name == "宋体" else name)
    if color:
        run.font.color.rgb = RGBColor(*color)


def para(doc, text="", size=10.5, bold=False, align=None, indent=True,
         space_after=3, line_spacing=1.5, name="宋体", color=None, space_before=0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if text:
        r = p.add_run(text)
        set_font(r, name=name, size=size, bold=bold, color=color)
    return p


def h1(doc, text):
    return para(doc, text, size=14, bold=True, indent=False, space_after=6,
                space_before=12, name="黑体")


def h2(doc, text):
    return para(doc, text, size=11.5, bold=True, indent=False, space_after=4,
                space_before=8, name="黑体")


def caption(doc, text):
    return para(doc, text, size=9, align="center", indent=False, space_after=8,
                line_spacing=1.2)


def add_image(doc, filename, width_inch=6.0):
    path = os.path.join(IMG, filename)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(path, width=Inches(width_inch))
    return p


def add_table(doc, headers, rows, widths=None, font_size=9):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        set_font(r, "黑体", font_size, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            set_font(r, "宋体", font_size)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    return table


def pct(x):
    return f"{x * 100:.1f}"


# --------------------------------------------------------------------------
# document
# --------------------------------------------------------------------------
def build():
    with open(RESULT, encoding="utf-8") as fh:
        data = json.load(fh)

    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.1)
    sec.right_margin = Inches(1.1)

    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(10.5)

    # ------------------------------------------------------------- cover
    para(doc, "", indent=False)
    para(doc, "", indent=False)
    para(doc, "《人工智能》期末课程论文", size=20, bold=True, align="center",
         indent=False, space_after=18, name="黑体")
    para(doc, "面向知识图谱多跳问答的", size=18, bold=True, align="center",
         indent=False, space_after=2, name="黑体")
    para(doc, "混合推理路径搜索系统", size=18, bold=True, align="center",
         indent=False, space_after=4, name="黑体")
    para(doc, "——A*/MCTS 搜索、遗传优化与语义校准", size=12, align="center",
         indent=False, space_after=40, name="楷体")

    cover_lines = [
        ("学    院", "数学与信息学院（软件学院）"),
        ("专    业", "软件工程"),
        ("姓    名", "方泽才"),
        ("学    号", "202425310306"),
        ("指导教师", "王美华   副教授"),
        ("Github 网址", GITHUB),
        ("拟投期刊", "《计算机应用研究》"),
        ("提交日期", "2026 年 1 月 5 日"),
    ]
    for label, value in cover_lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(1.4)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.5
        r = p.add_run(f"{label}：")
        set_font(r, "宋体", 12)
        r2 = p.add_run(value)
        set_font(r2, "宋体", 12)
        r2.underline = True

    doc.add_page_break()

    # ------------------------------------------------------------ title
    para(doc, "面向知识图谱多跳问答的混合推理路径搜索系统", size=16, bold=True,
         align="center", indent=False, space_after=4, name="黑体")
    para(doc, "方泽才", size=11, align="center", indent=False, space_after=2)
    para(doc, "（华南农业大学 数学与信息学院，广东 广州 510642）", size=9,
         align="center", indent=False, space_after=10)

    # ---------------------------------------------------------- abstract
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.4
    r = p.add_run("摘  要：")
    set_font(r, "黑体", 10, bold=True)
    abstract = (
        "知识图谱多跳问答要求系统在图上找到连接主题实体与答案的多步关系路径，其难点在于搜索空间随跳数指数增长、"
        "自然语言意图与图关系之间存在语义鸿沟，以及大模型直接生成答案时容易产生幻觉。本文设计并实现了一个面向"
        "知识图谱多跳问答的混合推理路径搜索系统 KG-MHQA。系统以关系触发词典和词干化匹配为桥梁，将问题中的意图词"
        "与路径上的关系逐一对齐；利用由知识图谱关系模式自动归纳的答案类型本体（导演、编剧、演员、年份、类型、语言等）"
        "对候选路径的终点施加一致性约束；在搜索层面融合 A* 启发式搜索、蒙特卡洛树搜索（MCTS）与遗传算法三种策略，"
        "通过共识投票集成候选路径，并以小样本 Platt 校准把路径得分映射为可靠的置信度。在 MetaQA（WikiMovies）"
        "数据集上的实验表明：在 1/2/3-hop 三个子集上，本文系统的 Hits@1 分别为 95.5%、98.8% 和 91.3%，"
        "三子集平均 95.2%，显著优于词重叠基线（51.7%）与全枚举 BFS 基线（89.9%）；消融实验表明，关系意图匹配是"
        "最主要的增益来源，答案类型约束在 3-hop 上带来 13.1 个百分点的提升，A* 与 MCTS 的集成在 3-hop 上比最优"
        "单项再提升 3.6 个百分点。系统同时提供本地后端与浏览器前端，以 SVG 展示证据路径，答案始终由图谱路径支撑，"
        "从机制上抑制了幻觉的产生。"
    )
    r = p.add_run(abstract)
    set_font(r, "宋体", 10)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("关键字：")
    set_font(r, "黑体", 10, bold=True)
    r = p.add_run("知识图谱问答；多跳推理；A* 搜索；蒙特卡洛树搜索；遗传算法；置信度校准")
    set_font(r, "宋体", 10)

    # ---------------------------------------------------------- chapter 1
    h1(doc, "一、背景与目标")
    h2(doc, "1.1 研究背景")
    para(doc, "知识图谱（Knowledge Graph, KG）以三元组 (h, r, t) 的形式组织事实知识，是人工智能实现可解释推理的"
              "重要基础设施。基于知识图谱的问答（KGQA）要求系统理解自然语言问题，并在图谱上定位答案。相比单跳问答，"
              "多跳问答的答案无法从主题实体的一跳邻居直接得到，而需要沿若干条关系边进行组合推理。例如"
              "“who directed the movies starred by [John Krasinski]”需要先由演员反查其参演的电影，再沿 directed_by "
              "关系得到导演；“the films that share directors with [X] were in which languages”则需要先找到与 X "
              "共享导演的影片，再读取这些影片的语言。")
    para(doc, "多跳 KGQA 的挑战主要体现在三个方面。第一是搜索空间爆炸：知识图谱的实体度数分布高度偏斜，本文使用的"
              "WikiMovies 图谱平均度数为 6.18，最大度数达到 4176（年份等枢纽节点），三跳路径的数量随度数呈指数增长，"
              "朴素枚举难以承受。第二是语义鸿沟：问题使用自然语言（starred、released、share），图谱使用结构化关系名"
              "（starred_actors、release_year），二者之间需要建立映射；同时问题的语序与路径的展开顺序往往不一致"
              "（“who directed the movies starred by X”中 directed 在前、starred 在后，而路径要从 starred 走起），"
              "进一步增加了匹配难度。第三是幻觉与置信度不可靠：大语言模型直接生成答案时可能脱离图谱事实产生幻觉，"
              "即使答案正确，其置信度也常常与真实正确率不匹配。")
    h2(doc, "1.2 问题定义")
    para(doc, "给定知识图谱 G = (E, R, T)、自然语言问题 q 与跳数 h，系统需要输出答案实体 a 以及一条从主题实体 e0 "
              "出发、长度为 h 的路径 P = (e0, r1, e1, …, rh, eh)，使得 eh = a，且该路径能够作为答案的证据。"
              "系统实质上需要学习一个打分函数 s(q, P)，并按 s 对候选路径排序。由于路径上的每条边都来自图谱，"
              "答案天然被图谱事实约束，这为抑制幻觉提供了机制上的保证。")
    h2(doc, "1.3 研究目标")
    para(doc, "围绕上述挑战，本文设定三个研究目标：（1）构建结构化语义打分器，设计关系意图匹配与答案类型一致性两个"
              "信号，在不依赖大规模预训练模型的前提下弥合自然语言与图谱关系之间的语义鸿沟；（2）实现混合路径搜索，"
              "将 A* 启发式搜索、MCTS 树搜索与遗传算法结合，在受限的搜索预算下高效召回候选路径，并通过共识投票集成"
              "提升稳定性；（3）实现校准与系统落地，用小样本 Platt 校准输出可靠置信度，并实现一个带路径可视化前端"
              "与本地后端的可运行系统。")

    # ---------------------------------------------------------- chapter 2
    h1(doc, "二、相关技术与工具准备")
    h2(doc, "2.1 编程语言与环境")
    para(doc, "系统使用 Python 3.13 实现，算法部分依赖 numpy、scipy 与 scikit-learn（逻辑回归校准），图表使用 "
              "Pillow 绘制；演示系统仅使用 Python 标准库（http.server）与原生 HTML/SVG，不依赖第三方 Web 框架。"
              "全部实验在 CPU 上完成，单条问题平均耗时 1～60 毫秒，无需 GPU。")
    h2(doc, "2.2 核心算法组件")
    para(doc, "（1）A* 搜索：以 f(n) = g(n) + h(n) 评价搜索节点，g 为已匹配的意图得分，h 为剩余步数可获得的乐观得分"
              "上界，按 f 从小到大扩展节点，在预算内优先探索更有希望的路径。")
    para(doc, "（2）蒙特卡洛树搜索（MCTS）：以 UCB1 公式平衡探索与利用，通过带偏置的 rollout 评估完整路径，"
              "适合在较大的分支因子下做蒙特卡洛评估。")
    para(doc, "（3）遗传算法（GA）：以关系序列为个体编码，采用锦标赛选择、单点交叉与单基因变异，适应度定义为"
              "该序列在图上从主题实体实例化后所得路径的最高分。")
    para(doc, "（4）Platt 校准：以逻辑回归拟合 p = σ(a·s + b)，把原始路径得分 s 映射为“答案正确”的概率，"
              "并用期望校准误差（ECE）、Brier 分数和高置信错误率（HCE）评价校准质量。")
    h2(doc, "2.3 数据集")
    para(doc, "MetaQA（WikiMovies）由 Zhang 等人于 AAAI 2018 提出，问题由模板生成并以方括号标注主题实体，"
              "包含 1/2/3-hop 三个子集。本文使用其 vanilla 文本版本，知识图谱统计如表 1 所示。实验从每个子集的 "
              "test 中固定随机种子抽取 600 条作为测试集，从 dev 中抽取 120 条作为校准集。")
    caption(doc, "表 1  WikiMovies 知识图谱与测试集统计")
    add_table(doc, ["项目", "数值"], [
        ["三元组数量", "134,741"],
        ["实体数量", "43,234"],
        ["关系种类", "9（directed_by / written_by / starred_actors / release_year / has_genre / in_language / has_tags / has_imdb_rating / has_imdb_votes）"],
        ["平均度数", "6.18"],
        ["最大度数", "4,176"],
        ["测试集样本数（1/2/3-hop）", "600 / 600 / 600"],
    ], widths=[1.6, 4.6], font_size=9)
    h2(doc, "2.4 系统总体架构")
    para(doc, "系统分为五层（图 1）：问题解析层负责实体链接、意图词抽取与期望答案类型推断；混合路径搜索层在图谱上"
              "并行运行 A*、MCTS 与遗传算法；结构化语义打分对候选路径计算关系意图匹配分与类型一致性信号；"
              "集成与校准层完成共识投票与小样本 Platt 校准；输出与系统层给出答案、证据路径、置信度，并由前端可视化。")
    add_image(doc, "fig_arch.png", 6.1)
    caption(doc, "图 1  KG-MHQA 系统总体架构")

    # ---------------------------------------------------------- chapter 3
    h1(doc, "三、算法设计与实现")
    h2(doc, "3.1 总体流程")
    para(doc, "给定问题 q，系统首先由方括号标注（无标注时退化为对图谱实体的最长字符串匹配）抽取主题实体 e0，"
              "去除实体后得到意图文本；随后根据疑问词与角色词推断期望答案类型；接着在图上分别运行 A*、MCTS、GA "
              "三种搜索，得到候选路径集合；每条路径经打分器计算得分；最后由共识投票集成输出 top-1 答案与证据路径，"
              "并用 Platt 校准给出置信度。")
    h2(doc, "3.2 关系意图匹配")
    para(doc, "问题中的意图词经停用词过滤与轻量词干化（复数、过去式、动名词、施事名词的规则剥离）后，与九个关系的"
              "触发词典进行匹配，词典节选见表 2。路径打分定义为路径各条边与问题意图词的一对一最优匹配的平均分："
              "每条边尽量匹配一个尚未被占用的意图词；若某条边没有可匹配的新词，则允许复用已匹配的词，但乘以折扣"
              "系数 δ。一般问题取 δ = 0.7；当问题包含 share、same、together、co-stars 等“共享”语义时取 δ = 0.95，"
              "用于处理“the films that share actors with X”这类需要同一关系往返两次的句式。")
    caption(doc, "表 2  关系触发词典（节选）")
    add_table(doc, ["关系", "触发词（词干化前）"], [
        ["directed_by", "direct, directed, director, directors, directing"],
        ["written_by", "write, wrote, written, writer, author, creator, screenwriter, script"],
        ["starred_actors", "star, starred, actor, actress, act, acted, cast, appear, co-stars"],
        ["release_year", "year, release, released, date, when"],
        ["has_genre", "genre, genres, type, types, kind"],
        ["in_language", "language, languages, spoken, speak"],
        ["has_tags", "about, tag, tags, plot, describing, words, theme"],
    ], widths=[1.5, 4.7], font_size=9)
    para(doc, "需要特别说明的是，同一个关系可能被多个意图词触发（如“released”与“when”都对应 release_year）。"
              "若不去重，问题会被误认为要求两次 release_year 跳，导致错误路径得分虚高。因此本文在生成意图词时"
              "按关系去重，每个关系只保留第一次出现的意图词。")
    h2(doc, "3.3 答案类型一致性")
    para(doc, "仅靠关系匹配不足以区分结构相似但答案类型不同的路径。例如“who directed movies that share actors "
              "with X”与“who starred in movies that share directors with X”都包含 directed 与 actors 两个意图词，"
              "对应的关系序列互为逆序，仅凭词袋匹配会打平。为此，本文从图谱的关系模式自动归纳实体类型："
              "release_year 的终点为 year，has_genre 的终点为 genre，in_language 的终点为 language，has_tags 的"
              "终点为 tag；directed_by、written_by、starred_actors 的终点分别为 director、writer、actor，起点为 "
              "movie。一个实体可以同时拥有多个类型（例如自编自导的导演同时是 director 与 writer）。")
    para(doc, "期望答案类型由问题推断：值类型优先（year、genre、language、tag）；否则在疑问词 who 附近寻找角色线索，"
              "取距离 who 最近的角色词——在“who directed the movies acted by X”中 who 之后的 directed 决定期望为 "
              "director，而在“… were written by who”中 who 之前的 written 决定期望为 writer。终点类型与期望一致"
              "则加分（+0.35），冲突则减分（−0.35），无法判断时保持原分。")
    h2(doc, "3.4 A* 启发式搜索")
    para(doc, "A* 以路径前缀为节点。g(n) 为前缀已匹配的意图得分之和的相反数，h(n) 为剩余步数内最多还能匹配的意图"
              "词数量的相反数（可采纳上界），f(n) = g(n) + h(n)。扩展时优先弹出 f 最小者，f 相同时优先深度更大的"
              "节点，以便尽快到达完整路径。搜索预算设为 800 次节点扩展。")
    h2(doc, "3.5 MCTS 树搜索")
    para(doc, "MCTS 以路径前缀为树节点，每次迭代包含选择、扩展、模拟、回传四个阶段。选择阶段按 UCB1 公式"
              "Q/N + c·√(ln N_parent / N) 选择子节点（c = 1.2）；扩展阶段从当前节点的未尝试边中随机取一条；"
              "模拟阶段以与关系相似度成正比的概率采样后续边直至达到目标跳数；奖励取完整路径的打分并沿树回传。"
              "每次搜索执行 120 次模拟。")
    h2(doc, "3.6 遗传算法")
    para(doc, "GA 以长度等于跳数的关系序列（关系名与方向）为个体。初始种群由 A* 与 MCTS 找到的 top 候选路径的关系"
              "序列构成，并用经过实例化验证的单基因变异体补足，避免大量不可达序列。每代通过锦标赛选择保留精英，"
              "进行单点交叉与 30% 概率的单基因变异，适应度定义为该序列在图上从主题实体实例化后所得路径的最高分。"
              "GA 被设计为“严格更优才替换”的精炼步骤：只有当 GA 找到的路径得分严格高于当前最优时才替换，"
              "从而保证加入 GA 不会使结果变差。")
    h2(doc, "3.7 共识投票集成")
    para(doc, "A* 与 MCTS 各自对候选 (答案, 路径) 投票，每个搜索器对同一路径至多投一票，避免某个搜索器因重复"
              "返回同一候选而主导排序。排序时先按得分降序，得分相同时按票数降序，从而利用多个搜索器的一致性"
              "打破平局。")
    h2(doc, "3.8 小样本置信度校准")
    para(doc, "在校准集（每跳 120 条 dev 问题）上收集路径得分与是否答对，拟合 Platt 校准器。校准后的概率用于"
              "前端置信度条与高置信错误率统计。由于校准只改变得分的解释方式而不改变排序，它不影响 Hits@1，"
              "但能让置信度与真实正确率更一致。")
    h2(doc, "3.9 系统实现")
    para(doc, "后端 app/server.py 仅依赖 Python 标准库，提供 /api/query 与 /api/stats 两个接口，启动时加载"
              "知识图谱并在内存中建立正反邻接表；前端 app/static/index.html 为单页应用，可输入问题、选择跳数与"
              "搜索策略，并以 SVG 展示证据路径（正向边为实线箭头，反向边为虚线并标注“逆”），同时给出候选答案表"
              "与图谱统计。运行 python app/server.py 后访问 http://127.0.0.1:8000 即可使用，界面如图 2 所示。")
    add_image(doc, "demo_ui.png", 6.1)
    caption(doc, "图 2  演示系统界面与推理路径可视化（2-hop 示例）")

    # ---------------------------------------------------------- chapter 4
    h1(doc, "四、测试结果与分析")
    h2(doc, "4.1 测试环境")
    para(doc, "测试在 x86-64 CPU 平台完成，Python 3.13，numpy 2.5、scipy 1.18、scikit-learn 1.9，未使用 GPU。"
              "知识图谱加载耗时约 0.3 秒，单条问题的推理耗时在 0.1～60 毫秒之间。")
    h2(doc, "4.2 评价指标")
    para(doc, "采用以下指标：（1）Hits@1，top-1 答案命中标准答案集合的比例；（2）F1，单答案预测与多答案标准集合"
              "的调和平均；（3）平均耗时（毫秒/题）；（4）期望校准误差 ECE、Brier 分数与高置信错误率 HCE"
              "（置信度不低于 0.8 但答错的样本占比）。")

    configs = [
        "BFS + 词重叠",
        "BFS + 关系匹配",
        "BFS + 关系匹配 + 类型",
        "A* + 完整打分",
        "MCTS + 完整打分",
        "A*+MCTS",
        "A*+MCTS+GA（本文）",
    ]
    short = {
        "BFS + 词重叠": "BFS + 词重叠",
        "BFS + 关系匹配": "BFS + 关系匹配",
        "BFS + 关系匹配 + 类型": "BFS + 关系匹配 + 类型",
        "A* + 完整打分": "A* + 完整打分",
        "MCTS + 完整打分": "MCTS + 完整打分",
        "A*+MCTS": "A* + MCTS",
        "A*+MCTS+GA（本文）": "A* + MCTS + GA（本文）",
    }
    rows = []
    for cfg in configs:
        h1v = data["1"][cfg]["hits@1"]
        h2v = data["2"][cfg]["hits@1"]
        h3v = data["3"][cfg]["hits@1"]
        avg = (h1v + h2v + h3v) / 3
        lat = (data["1"][cfg]["avg_latency_ms"] + data["2"][cfg]["avg_latency_ms"]
               + data["3"][cfg]["avg_latency_ms"]) / 3
        rows.append([short[cfg], pct(h1v), pct(h2v), pct(h3v), pct(avg), f"{lat:.1f}"])
    caption(doc, "表 3  各配置在 MetaQA 三个子集上的 Hits@1（%）、平均值与平均耗时（n=600）")
    add_table(doc, ["配置", "1-hop", "2-hop", "3-hop", "平均", "耗时/ms"],
              rows, widths=[1.9, 0.8, 0.8, 0.8, 0.8, 0.9], font_size=9)

    h2(doc, "4.3 主结果分析")
    para(doc, "从表 3 与图 3 可以得到以下结论。")
    para(doc, "（1）词重叠基线在 1/2/3-hop 上分别只有 74.0%、51.3%、29.8%，平均 51.7%。这说明仅靠关系名与问题"
              "字面的词重叠无法应对多跳语义：多跳问题中“who directed … starred …”同时包含两个关系词，词重叠"
              "无法判断哪个关系应该先走，也无法处理“share actors”这类需要关系往返的句式。")
    para(doc, "（2）引入关系意图匹配后，三个子集分别提升到 95.0%、99.0%、75.7%，平均 89.9%，相对词重叠基线"
              "提升 38.2 个百分点，是最主要的增益来源。这说明把关系名拆解为触发词、并做一对一最优匹配与复用折扣，"
              "能够有效对齐自然语言意图与图关系。")
    para(doc, "（3）答案类型约束对 1-hop 与 2-hop 基本没有影响（1-hop 保持 95.0%，2-hop 由 99.0% 微降至 98.8%），"
              "但在 3-hop 上把 Hits@1 从 75.7% 提升到 88.8%，提升 13.1 个百分点。原因是跳数越深，结构相似、"
              "意图词相同但答案类型不同的干扰路径越多，类型约束的价值才显现出来；而 1-hop 的候选路径本来就少，"
              "类型信息难以提供额外区分度。")
    para(doc, "（4）在 3-hop 上，A* 单项为 85.3%，MCTS 单项为 87.7%，二者集成为 91.3%，比最优单项高 3.6 个百分点，"
              "也高于全枚举 BFS 的 88.8%。这说明两种搜索策略存在互补性：A* 依赖意图得分做启发，能快速到达高匹配"
              "路径；MCTS 通过随机 rollout 覆盖了 A* 启发式可能忽略的分支。")
    para(doc, "（5）GA 精炼后的结果与 A*+MCTS 持平（91.3%），没有带来额外提升，原因将在第五章分析。最终系统"
              "（A*+MCTS+GA）三个子集的平均 Hits@1 为 95.2%，高于所有对照配置。")
    add_image(doc, "fig_ablation.png", 6.1)
    caption(doc, "图 3  各配置在三个子集上的 Hits@1 对比")

    h2(doc, "4.4 消融与校准分析")
    rows = []
    for cfg in configs:
        e1 = data["1"][cfg]["ece"]
        e2 = data["2"][cfg]["ece"]
        e3 = data["3"][cfg]["ece"]
        hce3 = data["3"][cfg]["high_conf_error"]
        b3 = data["3"][cfg]["brier"]
        rows.append([short[cfg], f"{e1:.3f}", f"{e2:.3f}", f"{e3:.3f}", f"{b3:.3f}", f"{hce3:.3f}"])
    caption(doc, "表 4  校准指标：各子集 ECE 与 3-hop 的 Brier、高置信错误率")
    add_table(doc, ["配置", "ECE-1hop", "ECE-2hop", "ECE-3hop", "Brier-3hop", "HCE-3hop"],
              rows, widths=[1.9, 0.9, 0.9, 0.9, 0.9, 0.9], font_size=9)
    para(doc, "表 4 给出校准后的指标。可以看到：词重叠基线的 ECE 高达 0.228～0.478，说明其得分与正确率严重失配；"
              "引入关系匹配后 ECE 降到 0.002～0.064；本文系统在 1-hop 上的 ECE 为 0.020、HCE 为 0.045，"
              "优于同配置下未校准的打分。3-hop 上由于存在并列的高分错误路径，HCE 仍偏高（0.071），"
              "这是后续需要改进的方向。")
    add_image(doc, "fig_ablation_3hop.png", 5.6)
    caption(doc, "图 4  3-hop 子集上的逐模块消融（Hits@1）")

    h2(doc, "4.5 误差分析")
    para(doc, "对 3-hop 的错误样本进行人工检查，可以把错误归为三类。第一类是同名实体歧义：例如"
              "“when was [Angels in the Outfield] released”的图谱中同时存在 1951 年与 1994 年两个同名条目，"
              "系统返回 1994 而标准答案为 1951，这类错误与推理能力无关，只能通过消歧或答案频率先验缓解。"
              "第二类是期望类型判断失误：当问题同时出现多个角色词且疑问词位置特殊时，最近角色词规则仍可能"
              "选错线索。第三类是打分并列：当多条路径的意图匹配与类型信号完全相同时，只能依靠共识投票或枚举"
              "顺序决胜，这也是 GA 难以发挥作用的直接原因。")

    # ---------------------------------------------------------- chapter 5
    h1(doc, "五、问题与改进思路")
    h2(doc, "5.1 实践中遇到的问题及解决办法")
    para(doc, "（1）BFS 枚举的枢纽爆炸。年份、类型等枢纽节点的度数可达 4176，朴素 BFS 在第二层就会生成数万条"
              "路径，早期版本因此出现大量“no path found”。解决办法是逐层限制前缀数量（宽度 3000），保证搜索"
              "能够到达目标深度，同时把单题耗时控制在可接受范围。")
    para(doc, "（2）意图词重复计数。问题“when was X released”中的 when 与 released 都触发 release_year，"
              "早期实现把它当成两次关系需求，使重复 release_year 的错误路径得分虚高。按关系对意图词去重后，"
              "2-hop 的准确率由 0.947 回升到 0.987。")
    para(doc, "（3）类型信号的双刃剑。早期版本用“问题中第一个出现的角色词”判断期望类型，在“the movies starred "
              "by X were written by who”这类疑问词后置的句式中判断为 actor，导致 2-hop 准确率从 98.7% 跌到 90.7%。"
              "改为“距离 who 最近的角色线索”后恢复到 98.8%，并在 3-hop 上取得 13.1 个百分点的提升。")
    para(doc, "（4）打分饱和与并列。类型加分使大量路径分数并列（如 1.35 分），排序依赖枚举顺序，集成时不同"
              "搜索器的结果互相覆盖。引入共识投票（每个搜索器对同一路径至多一票）后，3-hop 的集成结果由 0.887 "
              "提升到 0.913。")
    para(doc, "（5）遗传算法的边际贡献有限。关系序列空间大小为 18^3 = 5832，随机变异大多无法在图上实例化；"
              "而分数饱和又使 GA 很难找到严格更优的路径。最终将 GA 设计为“严格更优才替换”的精炼步骤，"
              "保证单调性，但消融结果显示其增益为 0。这是本文的一个负结果，也说明在模板化程度高的数据集上，"
              "搜索策略的收益上限受限于打分器的区分度。")
    h2(doc, "5.2 后续改进方向")
    para(doc, "（1）语义打分升级。当前打分器是词典加词干的轻量实现，可以替换为预训练语言模型或在线大模型接口"
              "（系统已预留可插拔的打分器接口），在语义多样性更高的数据集（WebQSP、CWQ）上验证。"
              "（2）类型本体细化与自动学习。当前类型本体由关系模式人工归纳，可以从训练集自动学习类型分布，"
              "并引入多类型概率。"
              "（3）遗传算法改进。把编码从关系序列改为路径本身，引入基于公共节点的路径交叉，使变异直接作用于"
              "可行解空间。"
              "（4）拒答与不确定性。当最高分低于阈值或并列严重时输出“不确定”，进一步降低高置信错误率。")

    # ---------------------------------------------------------- chapter 6
    h1(doc, "六、结论")
    h2(doc, "6.1 算法实践全程回顾")
    para(doc, "本文围绕知识图谱多跳问答中的路径搜索问题，完成了一个从数据、算法到系统的完整实践：搭建了 "
              "MetaQA 数据管道；实现了关系意图匹配与答案类型一致性打分器；实现了 A*、MCTS、GA 三种搜索策略"
              "及其共识投票集成；实现了小样本 Platt 校准；并实现了带路径可视化的前后端演示系统。最终系统在 "
              "1/2/3-hop 三个子集上的 Hits@1 分别为 95.5%、98.8%、91.3%，平均 95.2%。")
    h2(doc, "6.2 提炼收获")
    para(doc, "第一，多跳推理的性能瓶颈往往不在搜索算法本身，而在打分函数的区分度。实验显示，仅把关系名拆解为"
              "触发词并做一对一匹配，就能带来 38.2 个百分点的提升，远超更换搜索策略带来的收益。第二，模块之间"
              "存在耦合：类型约束只有在候选路径足够多、干扰路径足够相似时才有价值，这正是它在 1-hop 无效而在 "
              "3-hop 提升 13.1 个百分点的原因。第三，集成的收益来自互补性而非简单的数量叠加：A* 与 MCTS 的"
              "结合在 3-hop 上带来了 3.6 个百分点的提升，而 GA 由于与二者同质，未能提供额外增益。")
    h2(doc, "6.3 存在的不足与局限性")
    para(doc, "（1）打分器依赖人工构造的触发词典，跨领域迁移时需要重新维护；（2）答案类型本体由关系模式归纳，"
              "对开放式图谱的覆盖有限；（3）高置信错误率在 3-hop 上仍有 0.071，校准对并列高分路径无能为力；"
              "（4）实验仅在模板化的 MetaQA 上进行，尚未在 WebQSP 等真实问题上验证；（5）GA 模块虽然完整实现，"
              "但在当前打分器下没有表现出增益。")

    # ---------------------------------------------------------- references
    h1(doc, "参 考 文 献")
    refs = [
        "Zhang Y, Dai H, Kozareva Z, et al. Variational reasoning for question answering with knowledge graph[C]//Proceedings of the AAAI Conference on Artificial Intelligence, 2018, 32(1): 6069-6076.",
        "Sun H, Dhingra B, Zaheer M, et al. Open domain question answering using early fusion of knowledge bases and text[C]//Proceedings of EMNLP, 2018: 4231-4242.",
        "Sun H, Bedrax-Weiss T, Cohen W W. PullNet: Open domain question answering with iterative retrieval on knowledge bases and text[C]//Proceedings of EMNLP-IJCNLP, 2019: 2380-2390.",
        "Xiong W, Hoang T, Wang W Y. DeepPath: A reinforcement learning method for knowledge graph reasoning[C]//Proceedings of EMNLP, 2017: 564-573.",
        "Das R, Dhuliawala S, Zaheer M, et al. Go for a walk and arrive at the answer: Reasoning over paths in knowledge bases using reinforcement learning[C]//Proceedings of ICLR, 2018.",
        "Lan Y, He G, Jiang J, et al. Complex knowledge base question answering: A survey[J]. IEEE Transactions on Knowledge and Data Engineering, 2023, 35(11): 11196-11215.",
        "Luo L, Li Y, Haffari G, et al. Reasoning on graphs: Faithful and interpretable large language model reasoning[C]//Proceedings of ICLR, 2024.",
        "Sun J, Xu C, Tang L, et al. Think-on-graph: Deep and responsible reasoning of large language model on knowledge graph[C]//Proceedings of ICLR, 2024.",
        "Yao S, Yu D, Zhao J, et al. Tree of thoughts: Deliberate problem solving with large language models[C]//Proceedings of NeurIPS, 2023.",
        "Saxena A, Tripathi A, Talukdar P. Improving multi-hop question answering over knowledge graphs using knowledge base embeddings[C]//Proceedings of ACL, 2020: 4498-4507.",
        "Hart P E, Nilsson N J, Raphael B. A formal basis for the heuristic determination of minimum cost paths[J]. IEEE Transactions on Systems Science and Cybernetics, 1968, 4(2): 100-107.",
        "Kocsis L, Szepesvári C. Bandit based Monte-Carlo planning[C]//Proceedings of ECML, 2006: 282-293.",
        "Platt J. Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods[M]//Advances in Large Margin Classifiers. Cambridge: MIT Press, 1999: 61-74.",
        "Guo C, Pleiss G, Sun Y, et al. On calibration of modern neural networks[C]//Proceedings of ICML, 2017: 1321-1330.",
        "刘知远, 孙茂松, 林衍凯, 等. 知识图谱[M]. 北京: 高等教育出版社, 2018.",
    ]
    for i, ref in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.3
        p.paragraph_format.left_indent = Pt(24)
        p.paragraph_format.first_line_indent = Pt(-24)
        r = p.add_run(f"[{i}] {ref}")
        set_font(r, "宋体", 9)

    h1(doc, "项目源代码")
    para(doc, f"GitHub 仓库：{GITHUB}", indent=False, size=10)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    build()
