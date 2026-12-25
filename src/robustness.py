"""模擬 3 的結果有多依賴假設？

模擬 3 有兩個偏樂觀的地方：合成囉音和偵測樣板是同一種波形，而且囉音又大聲又密集。
這裡沿用模擬 3 選好的參數（不重新調整），一次只改一個假設，再看同樣 16 段測試錄音的結果。
另外以錄音為單位做 bootstrap，估計基準情況的 95% 信賴區間。
"""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common import RESULTS, save_json
from heart_lung import DUR, GATED, METHODS, detect, heart_gate, names, process, scene, score, summary

CASES = {
    "baseline": {},
    "varied_shape": dict(varied=True),                       # 囉音寬度隨機，不再和樣板相同
    "weaker_6dB": dict(crackle_db=6.0),                      # 囉音小聲一半
    "moving_path": dict(moving_path=True),                   # 心音到背部的路徑隨呼吸改變
    "sparse_1to2": dict(per_breath=(1, 3)),                  # 每次吸氣只有 1–2 個
    "all_three": dict(varied=True, crackle_db=6.0, per_breath=(1, 3)),
    "dry": dict(wet=False),
}


def job(a):
    case, name, seed, k, r = a
    sc = scene(name, seed, hlr_db=20, **CASES[case])
    return case, score(heart_gate(detect(process(sc, METHODS[-1]), k), sc, r), sc["events"])


def main(workers=4):
    k, r = json.loads((RESULTS / "heart_lung.json").read_text(encoding="utf-8"))[GATED]["parameter"]
    jobs = [(c, n, i + (50 if c == "dry" else 0), k, r) for c in CASES for i, n in enumerate(names()) if i >= 8]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(job, jobs))
    got = {c: np.array([s for cc, s in res if cc == c]) for c in CASES}
    minutes = DUR / 60
    dry = got.pop("dry")[:, 1] / minutes
    out = {"dry_per_min": dict(median=round(float(np.median(dry)), 1), max=round(float(dry.max()), 1))}
    for c, s in got.items():
        wet = s[:, :2].sum(1) / minutes
        auc = np.mean([(a > b) + .5 * (a == b) for a in wet for b in dry])
        out[c] = dict(**summary(s.sum(0)), true_per_min=round(float((s[:, 0] + s[:, 2]).mean() / minutes), 1),
                      per_min_median=round(float(np.median(wet)), 1), per_min_min=round(float(wet.min()), 1), auc_recording=round(float(auc), 3))
    rng, s = np.random.default_rng(0), got["baseline"]
    b = s[rng.integers(0, len(s), (10000, len(s)))].sum(1)
    out["baseline_ci95"] = {n: np.round(np.quantile(b[:, 0] / (b[:, 0] + b[:, j]), [.025, .975]), 3).tolist() for n, j in (("ppv", 1), ("sensitivity", 2))}
    save_json("robustness", out)
    return out


if __name__ == "__main__":
    for k, v in main().items():
        print(k, v)
