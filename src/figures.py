"""把 results/ 的數字和幾段波形畫成報告用的圖。先跑完其他模擬再執行這支。"""
import json, sys
import numpy as np
from common import BLUE, GREY, INK, ORANGE, RESULTS, plt, setup_font
import coupling, heart_lung as hl, vortex

SEQ = ["#9dc8f7", "#519ced", "#2370cd", "#0e3d7e"]          # 同一色相由淺到深：代表數值大小


def load(name):
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def title(ax, tag, text):
    ax.set_title(f"({tag}) {text}", loc="left", fontsize=10.5, fontweight="bold", pad=8)


def fig_patch():
    fig, axs = plt.subplots(2, 2, figsize=(9.2, 6.4))
    # (a) 空氣間隙
    ax, f = axs[0, 0], np.geomspace(20, 1500, 300)
    ax.axvspan(20, 100, color="#f1f1ef", lw=0); ax.axvspan(350, 650, color="#fde6da", lw=0)
    for d, c in zip((10, 100, 300, 1000), SEQ):
        y = coupling.loss_db(f, d * 1e-6)
        ax.plot(f, y, color=c, lw=2)
        ax.annotate(f"{d} μm", (f[-1], y[-1]), xytext=(4, 0), textcoords="offset points", va="center", fontsize=9)
    ax.set(xscale="log", xlim=(20, 1500), ylim=(-38, 2), xlabel="頻率 (Hz)", ylabel="相對於完全貼合 (dB)")
    ax.set_xticks([20, 50, 100, 350, 650, 1500], ["20", "50", "100", "350", "650", "1500"]); ax.minorticks_off()
    ax.text(45, -36.5, "心音主要能量", ha="center", fontsize=9); ax.text(477, -36.5, "濕囉音", ha="center", fontsize=9)
    title(ax, "a", "空氣間隙主要衰減高頻")
    # (b) 間隙對偵測的影響
    ax, g = axs[0, 1], load("gap_effect")
    gaps = [0, 100, 300, 1000]
    for q, c, lab in ((-20, SEQ[1], "底噪 −20 dB"), (-10, SEQ[2], "底噪 −10 dB"), (0, SEQ[3], "底噪 0 dB")):
        ax.plot(range(4), [100 * g[f"noise{q}"][f"{x}um"]["sensitivity"] for x in gaps], color=c, lw=2, marker="o", ms=6, label=lab)
    ax.set_xticks(range(4), [f"{x} μm\n({g['heart_band_db'][f'{x}um']:.1f} dB)".replace("-", "−").replace("−0.0", "0") if x else "0\n(貼合)" for x in gaps])
    ax.set(ylim=(0, 75), ylabel="濕囉音偵測敏感度 (%)", xlabel="空氣間隙（括號內為心音頻帶的變化）")
    ax.legend(frameon=False, fontsize=9, loc="lower left"); title(ax, "b", "間隙越大，濕囉音越難偵測")
    # (c) 波形
    ax = axs[1, 0]
    name = hl.names()[16]                                    # 這一口氣 5 個囉音抓到 4 個
    sc = hl.scene(name, 16, hlr_db=20)
    k, r = load("heart_lung")[hl.GATED]["parameter"]
    y = hl.process(sc, "highpass+nlms"); found = hl.heart_gate(hl.detect(y, k), sc, r)
    a, b = int(4.4 * hl.FS), int(6.4 * hl.FS); t = sc["t"][a:b] - sc["t"][a]
    raw, out = sc["back"][a:b], y[a:b]
    ax.plot(t, raw / np.abs(raw).max() + 2.3, color=GREY, lw=.8); ax.plot(t, out / np.abs(out).max(), color=BLUE, lw=.8)
    ev = sc["events"][(sc["events"] >= a) & (sc["events"] < b)]; fd = found[(found >= a) & (found < b)]
    ax.plot((ev - a) / hl.FS, np.full(len(ev), -1.35), "|", color=INK, ms=9, mew=1.6)
    ax.plot((fd - a) / hl.FS, np.full(len(fd), -1.8), "^", color=ORANGE, ms=6)
    for yy, s in ((2.3, "處理前"), (0, "處理後"), (-1.35, "實際的濕囉音"), (-1.8, "程式的偵測")):
        ax.text(-.03, yy, s, ha="right", va="center", fontsize=9)
    ax.set(yticks=[], xlim=(0, 2), ylim=(-2.15, 3.45), xlabel="時間 (s)"); ax.spines["left"].set_visible(False)
    title(ax, "c", "背部訊號處理前後的比較（各自縮放）")
    # (d) 每分鐘偵測數
    ax, h = axs[1, 1], load("heart_lung")
    rng = np.random.default_rng(3)
    for i, m in enumerate(("highpass", "nlms", "highpass+nlms", hl.GATED)):
        for dx, key, c, lab in ((-.17, "per_min_dry", GREY, "沒有濕囉音"), (.17, "per_min_wet", BLUE, "有濕囉音")):
            v = np.array(h[m]["hlr20"][key])
            ax.plot(i + dx + rng.uniform(-.08, .08, len(v)), v, "o", color=c, ms=6, mec="white", mew=.8, label=lab if i == 0 else None)
    ax.set_xticks(range(4), ["單通道\n固定高通", "雙通道\nNLMS", "雙通道\n高通＋NLMS", "再加上\n心音閘控"])
    ax.set(ylabel="每分鐘偵測次數", ylim=(0, 300), xlim=(-.5, 3.5)); ax.legend(frameon=False, fontsize=9, loc="upper right")
    title(ax, "d", "加入心音閘控後，兩組完全分開")
    fig.get_layout_engine().set(w_pad=.12, h_pad=.12)
    fig.savefig(RESULTS / "fig_patch_simulation.png"); plt.close(fig)


def fig_vortex(measured=None, out=RESULTS / "fig_vortex.png"):
    """measured：可以換成論文實測聲場的截圖（±2.5 mm）；repo 裡的版本不放論文圖。"""
    _, x, plain, ideal, meas = vortex.main()
    from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("b", ["#ffffff", "#84b9f3", "#257de0", "#0e3d7e"])
    fig = plt.figure(figsize=(9.2, 4.6))
    fig.get_layout_engine().set(rect=(0, 0, .985, 1))
    left, right = fig.subfigures(1, 2, width_ratios=[1, 1.12])
    ax = left.subplots()
    ax.imshow(plt.imread(RESULTS.parent / "cad" / "render" / "lens.png")); ax.axis("off"); title(ax, "a", "透鏡結構（厚度放大 4 倍）")
    axs = right.subplots(2, 2)
    for ax, p, tag, s in zip(axs.flat, (plain, ideal, meas), "bcd", ("沒有透鏡", "設計厚度", "實際厚度")):
        if tag == "d" and measured is not None:
            ax.imshow(measured, extent=[-2.5, 2.5, -2.5, 2.5]); s = "論文實測聲場"
        else:
            im = ax.imshow(p / plain.max(), extent=[-2.5, 2.5, -2.5, 2.5], origin="lower", cmap=cm, interpolation="bicubic", vmin=0, vmax=1)
            s = "模擬：" + s
        ax.set(xlim=(-2.5, 2.5), ylim=(-2.5, 2.5), xticks=[-2, 0, 2], yticks=[-2, 0, 2], xlabel="mm"); title(ax, tag, s)
    cb = right.colorbar(im, ax=axs[0], shrink=.85, pad=.02); cb.set_label("相對聲壓", fontsize=9); cb.outline.set_visible(False)
    ax, e = axs[1, 1], np.linspace(0, .2, 21)
    v = np.array([np.quantile(vortex.null_ratio(s), [.5, .95]) for s in e])
    ax.fill_between(e * 100, 0, v[:, 1], color="#cce3fd", lw=0); ax.plot(e * 100, v[:, 0], color=BLUE, lw=2)
    ax.text(12.4, .06, "中位數", fontsize=9); ax.text(1.5, .33, "第 95 百分位", fontsize=9)
    ax.set(xlabel="透鏡厚度誤差 (%)", ylabel="中心聲壓（無透鏡焦點＝1）", xlim=(0, 20), ylim=(0, .5)); title(ax, "e", "模擬：厚度誤差")
    fig.savefig(out); plt.close(fig)


if __name__ == "__main__":
    setup_font()
    for name in sys.argv[1:] or ("patch", "vortex"):
        {"patch": fig_patch, "vortex": fig_vortex}[name]()
