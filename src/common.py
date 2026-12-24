"""共用工具：繪圖字型、路徑、存結果。"""
from __future__ import annotations
import json, os
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
DATA, RESULTS = ROOT / "data", ROOT / "results"
INK, GREY, BLUE, ORANGE, AQUA = "#191919", "#8a8f98", "#257de0", "#f47230", "#00b894"


def setup_font() -> None:
    """用環境變數 CJK_FONT 指定字型檔；沒有就找系統裡的 Noto／微軟正黑體。"""
    names = []
    for f in filter(None, os.environ.get("CJK_FONT", "").split(os.pathsep)):
        font_manager.fontManager.addfont(f)
        names.append(font_manager.FontProperties(fname=f).get_name())
    names = names or [n for n in ("Noto Sans TC", "Noto Sans CJK TC", "Microsoft JhengHei", "PingFang TC")
                      if n in {f.name for f in font_manager.fontManager.ttflist}] or ["DejaVu Sans"]
    plt.rcParams.update({"font.family": names, "axes.unicode_minus": True, "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#52606d",
        "axes.labelcolor": INK, "text.color": INK, "savefig.dpi": 220, "figure.constrained_layout.use": True})


def save_json(name: str, obj) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name.removesuffix('.json')}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
