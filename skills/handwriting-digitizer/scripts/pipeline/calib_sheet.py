"""Generate a printable handwriting calibration sheet (HTML + labels) from mined ambiguities."""
import html
import json
from pathlib import Path

OUT = Path("calibration")

SECTIONS = [
    ("A. 数字形态（每行写一遍，按平时速度）", [
        "0 6 8 9",
        "1 7 4",
        "2 3 5",
        "10 12 20 100 200 400",
        "60 150 180 0.5",
        "2.86 2.95 83.5 85.3 89.2 91.0",
        "0.1614 1.1752 1.2643",
        "13℃ 89%",
    ]),
    ("B. 数值与单位（带符号一起写）", [
        "-1V ~ +1V",
        "20mV 40mV 60mV 100mV 400mV",
        "2.86μA 2.95μA 15.6mA",
        "≈ ± → ∞",
        "5πx cos(5πx) e^x e^{-1}",
    ]),
    ("C. 样品编号与记录前缀", [
        "~/",
        "~/02-1#-2V",
        "~/05-1#-1V-光",
        "09-1#1V-2",
        "19-1#2V-5V-4",
        "pwd: user/2026.3.4-sample/01-1#-1V-1V",
    ]),
    ("D. 易混汉字与术语（连笔写）", [
        "器件 样品",
        "制备 准备",
        "探针台 键合机",
        "飞线 金手指 银浆",
        "半导体分析仪 高导电 封装",
        "需加热 暗 光 发光",
        "呈现完全的线性变化",
        "第一个点 第二点 第三点 左上 左下 右上 右下",
        "实验记录 实验楼 温度 湿度",
        "函数逼近 插值 误差",
        "最佳一致逼近 严格凸 交错点组",
        "定理 定义 旁注 下确界",
        "矩阵 特征值 特征向量 方程组 近似解",
        "有效算法 数学理论",
        "Runge现象 魏尔斯特拉斯",
    ]),
    ("E. 英文与缩写", [
        "GaAs PCB USER",
        "pwd Delay Hold CSV",
        "Vallee-Poussin Chebyshev",
        "span inf max min s.t.",
    ]),
    ("F. 公式符号（按你平时写法）", [
        "φ α β σ λ ε",
        "∑ ‖f−φ‖",
        "x₀ x₃ xₙ₊₁",
        "P_n E_n(f) P*",
        "∈ ⊆ ≤ ≥ ∀ ∃ ℝ",
        "max_{a≤x≤b} |f(x)−P_n(x)|",
        "f(x) ∈ C[a,b]",
        "e^{x₃} − a₁ = 0 ⇒ x₃ = ln a₁",
    ]),
]

FREEFORM = [
    "2026.3.4 实验楼101 温度13℃ 湿度89%",
    "GaAs核光电器件封装键合和基本电学性能测试",
    "1. 用银浆将高导电GaAs器件粘在PCB板上",
    "2. 用键合机进行飞线，四条线分别将四个单元连在板中间四个金手指上（需加热）",
]

CSS = """
@page { size: A4; margin: 10mm; }
body { font-family: "Microsoft YaHei", "SimHei", sans-serif; font-size: 10pt; color:#111; }
h1 { font-size: 15pt; margin: 0 0 2mm 0; }
.note { font-size: 8.5pt; color:#444; margin-bottom: 3mm; line-height: 1.5; }
h2 { font-size: 10.5pt; background:#ececec; padding:1mm 2mm; margin:4mm 0 1.5mm 0; }
table { width:100%; border-collapse: collapse; }
td { border-bottom: 0.3mm solid #bbb; padding: 1.2mm 1mm; vertical-align: middle; }
td.no { width: 8mm; color:#777; font-size:8.5pt; }
td.target { width: 66mm; }
td.write { width: 52mm; border: 0.35mm dashed #999; height: 11mm; }
.sign { margin-top: 3mm; font-size: 9pt; }
.free { margin-top: 2mm; font-size: 9.5pt; line-height: 1.9; }
.freebox { border: 0.35mm dashed #999; height: 46mm; margin-top: 2mm; }
@media print { .pagebreak { page-break-before: always; } }
"""


def build_html(items: list[dict]) -> str:
    rows_by_section: dict[str, list[dict]] = {}
    for it in items:
        rows_by_section.setdefault(it["category"], []).append(it)
    body = [
        "<h1>手写字迹校准表</h1>",
        "<div class='note'>用法：不要描摹左边印刷字，写在右侧空白框里；按平时记笔记的速度和连笔书写，每格写一遍，不要刻意写工整。"
        "平板可直接在 PDF 上写（Flexcil 等），写完导出 PDF；纸面写完用扫描王扫描成 PDF。"
        "完成后把文件放回 <b>E:\\handwriting\\calibration\\</b> 或告诉我路径。</div>",
    ]
    for sec_title, texts in SECTIONS:
        body.append(f"<h2>{html.escape(sec_title)}</h2>")
        body.append("<table>")
        for it in rows_by_section.get(sec_title, []):
            body.append(
                "<tr>"
                f"<td class='no'>{it['id']}</td>"
                f"<td class='target'>{html.escape(it['text'])}</td>"
                "<td class='write'></td><td class='write'></td>"
                "</tr>"
            )
        body.append("</table>")
    body += [
        "<div class='pagebreak'></div>",
        "<h2>G. 自由书写（照抄下面四行，按平时速度）</h2>",
        "<div class='free'>" + "<br>".join(html.escape(x) for x in FREEFORM) + "</div>",
        "<div class='freebox'></div>",
        "<div class='sign'>用笔：__________　纸面/平板：__________　书写速度：平时 / 较快</div>",
    ]
    return (
        "<!doctype html><html lang='zh'><head><meta charset='utf-8'>"
        f"<title>校准表</title><style>{CSS}</style></head><body>"
        + "\n".join(body)
        + "</body></html>"
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    items, idx = [], 0
    for sec_title, texts in SECTIONS:
        for text in texts:
            idx += 1
            items.append({"id": idx, "category": sec_title, "text": text})
    (OUT / "校准表.html").write_text(build_html(items), encoding="utf-8")
    (OUT / "labels.json").write_text(
        json.dumps(
            {"items": items, "freeform": FREEFORM},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"{idx} items -> {OUT / '校准表.html'}, {OUT / 'labels.json'}")


if __name__ == "__main__":
    main()