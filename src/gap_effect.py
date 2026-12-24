"""模擬 1 + 3 合起來：貼片邊緣翹起、多了一層空氣時，濕囉音還抓得到嗎？

把模擬 1 的空氣間隙響應套到到達皮膚的聲音，再走一次「高通 + NLMS + 心音把關」，參數沿用模擬 3 決定的值，不重新調整。
同時算心音頻帶（20–100 Hz）剩多少，看從心音能不能察覺貼片已經翹起。
"""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common import RESULTS, save_json
from heart_lung import GATED, METHODS, bp, detect, heart_gate, names, process, scene, score, summary

GAPS = (0, 100, 300, 1000)
NOISES = (-20, -10, 0)                                     # 感測器底噪（dB，呼吸音 RMS = 0）


def job(a):
    name, seed, gap, noise, k, r = a
    sc = scene(name, seed, gap_um=gap, sensor_noise_db=noise)
    y = process(sc, METHODS[-1])
    return (gap, noise), score(heart_gate(detect(y, k), sc, r), sc["events"]), np.sqrt(np.mean(bp(sc["back"], 20, 100) ** 2))


def main(workers=4):
    k, r = json.loads((RESULTS / "heart_lung.json").read_text(encoding="utf-8"))[GATED]["parameter"]
    jobs = [(n, i, g, q, k, r) for i, n in enumerate(names()) if i >= 8 for g in GAPS for q in NOISES]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(job, jobs))
    heart = {g: np.mean([20 * np.log10(h) for key, _, h in res if key == (g, -20)]) for g in GAPS}
    out = {f"noise{q}": {f"{g}um": summary(sum(c for key, c, _ in res if key == (g, q))) for g in GAPS} for q in NOISES}
    out["heart_band_db"] = {f"{g}um": round(heart[g] - heart[0], 1) for g in GAPS}
    save_json("gap_effect", out)
    return out


if __name__ == "__main__":
    for q, v in main().items():
        print(q, {g: (x if q.startswith("heart") else (float(x["sensitivity"]), float(x["ppv"]))) for g, x in v.items()})
