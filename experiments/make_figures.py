"""Draw the figures used in the paper with Pillow (no matplotlib needed).

Usage:
    python experiments/make_figures.py
"""
from __future__ import annotations

import json
import os
from typing import Dict, List

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT = os.path.join(ROOT, "experiments", "results", "main.json")
OUT_DIR = os.path.join(ROOT, "docs", "img")

FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

COLORS = ["#9fb3c8", "#5b8def", "#f0a63a", "#2e9e6b", "#8b5cf6", "#e05d5d", "#1f9d9d"]


def font(size: int, bold: bool = False):
    path = FONT_BOLD if bold and os.path.exists(FONT_BOLD) else FONT_PATH
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def grouped_bar(data: Dict, hops: List[str], configs: List[str], title: str,
                out_path: str, width: int = 1180, height: int = 560) -> None:
    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)
    f_title = font(22, True)
    f_axis = font(14)
    f_legend = font(13)
    f_val = font(12)

    if title:
        d.text((width // 2, 30), title, font=f_title, fill="#1c2430", anchor="mm")

    left, right, top, bottom = 80, width - 40, 60, height - 130
    plot_w, plot_h = right - left, bottom - top

    # y axis 0..1
    for i in range(6):
        y = bottom - plot_h * i / 5
        d.line([(left, y), (right, y)], fill="#e6e9ee", width=1)
        d.text((left - 10, y), f"{i / 5:.1f}", font=f_axis, fill="#6b7785", anchor="rm")

    n_cfg = len(configs)
    n_hop = len(hops)
    group_w = plot_w / n_hop
    bar_w = min(34, (group_w - 30) / n_cfg)

    for hi, hop in enumerate(hops):
        gx = left + hi * group_w + group_w / 2
        d.text((gx, bottom + 28), f"{hop}-hop", font=f_axis, fill="#1c2430", anchor="mm")
        total_w = n_cfg * bar_w
        for ci, cfg in enumerate(configs):
            val = data[hop][cfg]["hits@1"]
            x0 = gx - total_w / 2 + ci * bar_w
            y0 = bottom - plot_h * val
            d.rectangle([x0 + 1, y0, x0 + bar_w - 2, bottom], fill=COLORS[ci % len(COLORS)])
            d.text((x0 + bar_w / 2, y0 - 12), f"{val * 100:.1f}", font=f_val,
                   fill="#1c2430", anchor="mm")

    # legend in two rows
    per_row = 4
    col_w = plot_w / per_row
    for ci, cfg in enumerate(configs):
        row, col = divmod(ci, per_row)
        lx = left + col * col_w
        ly = height - 86 + row * 26
        d.rectangle([lx, ly, lx + 14, ly + 14], fill=COLORS[ci % len(COLORS)])
        d.text((lx + 20, ly + 7), cfg, font=f_legend, fill="#1c2430", anchor="lm")

    d.line([(left, bottom), (right, bottom)], fill="#9aa4b2", width=1)
    img.save(out_path)
    print("saved", out_path)


def horizontal_bar(items: List[tuple], title: str, out_path: str,
                   width: int = 1000, height: int = 460) -> None:
    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)
    f_title = font(22, True)
    f_axis = font(14)
    f_val = font(13)

    if title:
        d.text((width // 2, 30), title, font=f_title, fill="#1c2430", anchor="mm")
    left, right, top, bottom = 300, width - 90, 50, height - 40
    n = len(items)
    row_h = (bottom - top) / n

    for i, (name, val, color) in enumerate(items):
        y = top + i * row_h + row_h / 2
        d.text((left - 14, y), name, font=f_axis, fill="#1c2430", anchor="rm")
        bar_len = (right - left) * val
        d.rectangle([left, y - 12, left + bar_len, y + 12], fill=color)
        d.text((left + bar_len + 8, y), f"{val * 100:.1f}%", font=f_val,
               fill="#1c2430", anchor="lm")

    d.line([(left, top - 6), (left, bottom + 6)], fill="#9aa4b2", width=1)
    img.save(out_path)
    print("saved", out_path)


def main() -> None:
    with open(RESULT, encoding="utf-8") as fh:
        data = json.load(fh)
    os.makedirs(OUT_DIR, exist_ok=True)
    hops = [h for h in ("1", "2", "3") if h in data]

    configs = [
        "BFS + 词重叠",
        "BFS + 关系匹配",
        "BFS + 关系匹配 + 类型",
        "A* + 完整打分",
        "MCTS + 完整打分",
        "A*+MCTS",
        "A*+MCTS+GA（本文）",
    ]
    grouped_bar(data, hops, configs, "",
                os.path.join(OUT_DIR, "fig_ablation.png"), height=600)

    # horizontal bar: 3-hop ablation
    if "3" in data:
        items = []
        for ci, cfg in enumerate(configs):
            items.append((cfg, data["3"][cfg]["hits@1"], COLORS[ci % len(COLORS)]))
        horizontal_bar(items, "",
                       os.path.join(OUT_DIR, "fig_ablation_3hop.png"), height=420)

    # latency vs accuracy
    items = []
    for ci, cfg in enumerate(configs):
        lat = sum(data[h][cfg]["avg_latency_ms"] for h in hops) / len(hops)
        acc = sum(data[h][cfg]["hits@1"] for h in hops) / len(hops)
        items.append((f"{cfg}", acc, COLORS[ci % len(COLORS)]))
    horizontal_bar(items, "", os.path.join(OUT_DIR, "fig_avg.png"), height=420)


if __name__ == "__main__":
    main()
