"""模擬 4：警報可不可信？

(a) 由 LUST 研究公布的數字（Sherman 2016 社論）反推聽診的敏感度、特異度、PPV、NPV。
(b) 每分鐘判斷一次時，一個班會響幾次假警報，以及「最近 m 次有 k 次異常才響」能減少多少。
"""
import numpy as np
from common import save_json

BEDS, MINUTES = 30, 240                                      # 北榮一樓透析中心 30 床（講義）；一次透析約 4 小時


def auscultation(prev=.65, crackle_all=.21, spec=1 - .054):
    """prev：超音波有肺積水的比例；crackle_all：聽到囉音的比例；特異度 = 1 − 沒積水卻聽到囉音的比例。"""
    fp = (1 - prev) * (1 - spec)
    tp = crackle_all - fp
    sens = tp / prev
    npv = (1 - prev) * spec / (1 - crackle_all)
    return dict(sensitivity=round(sens, 3), specificity=round(spec, 3), ppv=round(tp / crackle_all, 3), npv=round(npv, 3))


def ppv(prev, sens=.9, spec=.9):
    return sens * prev / (sens * prev + (1 - spec) * (1 - prev))


def errors(rng, shape, p, rho):
    """每分鐘誤判率 p；rho 是相鄰兩分鐘錯誤的相關程度（0 = 獨立）。兩狀態馬可夫鏈。"""
    x = np.zeros(shape, bool)
    x[:, 0] = rng.random(shape[0]) < p
    u = rng.random(shape)
    for t in range(1, shape[1]):
        x[:, t] = u[:, t] < np.where(x[:, t - 1], p + rho * (1 - p), p * (1 - rho))
    return x


def alarms(x, k, m, refractory=15):
    """最近 m 分鐘有 k 次以上異常就響；響過後 refractory 分鐘內不重複響。回傳每床警報數。"""
    c = np.cumsum(np.pad(x, ((0, 0), (m, 0))).astype(int), axis=1)
    hit = c[:, m:] - c[:, :-m] >= k
    count, quiet = np.zeros(len(x), int), np.zeros(len(x), int)
    for t in range(x.shape[1]):
        fire = hit[:, t] & (quiet <= 0)
        count += fire
        quiet = np.where(fire, refractory, quiet - 1)
    return count


def delay(rng, sens, k, m, n=4000, horizon=60):
    """真的異常開始後，幾分鐘會響（中位數、平均）。"""
    x = rng.random((n, horizon)) < sens
    c = np.cumsum(np.pad(x, ((0, 0), (m, 0))).astype(int), axis=1)
    hit = c[:, m:] - c[:, :-m] >= k
    first = np.where(hit.any(1), hit.argmax(1) + 1, np.inf)
    return float(np.median(first)), round(float(np.mean(first[np.isfinite(first)])), 1), float(np.mean(first <= 10))


def main(shifts=200):
    rng, out = np.random.default_rng(0), {"auscultation_LUST": auscultation()}
    a = out["auscultation_LUST"]                             # LUST 收的是高風險病人；肺積水比例較低時，聽到囉音的可信度會下降
    out["auscultation_ppv_if_prev_30"] = round(ppv(.30, a["sensitivity"], a["specificity"]), 3)
    out["ppv_90_90"] = {str(p): round(ppv(p), 3) for p in (.44, .0572)}
    rules = {"1/1": (1, 1), "3/5": (3, 5), "4/6": (4, 6)}
    out["false_alarms_per_shift"] = {}
    for spec in (.90, .95, .99):
        for rho in (0.0, 0.5):
            x = errors(rng, (BEDS * shifts, MINUTES), 1 - spec, rho)
            out["false_alarms_per_shift"][f"spec={spec},rho={rho}"] = {n: round(alarms(x, *r).sum() / shifts, 1) for n, r in rules.items()}
    out["delay_sens0.8"] = {n: dict(zip(("median_min", "mean_min", "within_10min"), delay(rng, .8, *r))) for n, r in rules.items()}
    save_json("alarm", out)
    return out


if __name__ == "__main__":
    for k, v in main().items():
        print(k, v)
