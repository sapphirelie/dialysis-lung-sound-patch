"""模擬 3：雙通道自適應降噪（NLMS）能不能把濕囉音從心音裡救出來？

心音：PhysioNet/CinC Challenge 2016 training-a 的真實錄音（標示為 normal）。
肺音與濕囉音：合成。呼吸音 = 100–1000 Hz 帶通雜訊 × 呼吸包絡；
濕囉音 = 兩週期、越來越慢的正弦波，參數取 IDW 1.5 ms、2CD 10 ms（粗）與 0.7 ms、5 ms（細），Charbonneau et al., 2000。
前 8 筆錄音只用來選參數（偵測門檻、濾波器設定），其餘 16 筆才是測試集。
"""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, sosfilt, resample_poly
from common import DATA, save_json
from coupling import gap_response

FS, DUR = 4000, 28
CRACKLES = {"coarse": (1.5e-3, 10e-3), "fine": (0.7e-3, 5e-3)}
METHODS = ("raw", "highpass", "nlms", "highpass+nlms")
GATED = "highpass+nlms+gate"
RATIOS = (3, 6, 12, 25, 50)                                 # 心音閘控的寬嚴，調整集決定
KS = (4.5, 5, 5.5, 6, 6.5, 7, 8, 9, 10, 12)


def bp(x, lo, hi, order=4):
    return sosfiltfilt(butter(order, [lo, hi], "band", fs=FS, output="sos"), x)


def crackle(kind):
    """s(t)=sin(4π t^α)，t∈[0,1]：剛好兩個週期；α 由 IDW/2CD 決定。kind 也可以直接給 (IDW, 2CD)。"""
    idw, tcd = kind if isinstance(kind, tuple) else CRACKLES[kind]
    a = np.log(.25) / np.log(idw / tcd)
    t = np.arange(0, tcd, 1 / FS) / tcd
    return np.sin(4 * np.pi * t ** a) * np.minimum(1, 4 * (1 - t))


def random_shape(rng):
    """介於細、粗囉音之間的隨機寬度：IDW 約 0.5–1.5 ms、2CD 約 3.3–10 ms，各再加 ±15%。"""
    m = rng.uniform()
    return float((.5 + m) * rng.uniform(.85, 1.15) * 1e-3), float((3.3 + 6.7 * m) * rng.uniform(.85, 1.15) * 1e-3)


def load_heart(name):
    fs, x = wavfile.read(DATA / f"{name}.wav")
    x = resample_poly(x / 32768, FS // fs, 1)[FS // 2:FS // 2 + DUR * FS]
    x = bp(x, 20, 800)
    return x / np.sqrt(np.mean(x ** 2))


def smooth(rng, n, hz):
    x = sosfiltfilt(butter(2, hz, fs=FS, output="sos"), rng.standard_normal(n + 8 * FS))[4 * FS:4 * FS + n]
    return x / np.abs(x).max()


def scene(name, seed, hlr_db=10.0, crackle_db=12.0, leak=0.05, ref_noise_db=-40.0, motion=False, wet=True, gap_um=0, sensor_noise_db=-20.0,
          varied=False, per_breath=(3, 7), moving_path=False):
    """hlr_db：心音比呼吸音大幾 dB；crackle_db：囉音峰值比呼吸音 RMS 大幾 dB；leak：肺音漏進前胸參考通道的比例；
    sensor_noise_db：背部感測器與電路的底噪，以呼吸音 RMS 為 0 dB。
    varied：每個囉音的寬度都隨機（不再和偵測樣板相同）；per_breath：每次吸氣的囉音數範圍 [低, 高)；
    moving_path：心臟到背部的濾波路徑隨呼吸在兩組係數之間來回變化，而不是只有音量變化。"""
    rng, n = np.random.default_rng(seed), DUR * FS
    heart, t = load_heart(name), np.arange(n) / FS
    phase = (t / 4.0) % 1                                    # 每分鐘 15 次呼吸
    env = np.where(phase < .4, np.sin(np.pi * phase / .4), .45 * np.sin(np.pi * (phase - .4) / .6)) + .08
    lung = bp(rng.standard_normal(n), 100, 1000, 2) * env
    lung /= np.sqrt(np.mean(lung ** 2))
    events, ck = [], np.zeros(n)
    for b in range(int(DUR // 4) if wet else 0):                           # 每次吸氣中後段 3–6 個囉音；wet=False 則完全沒有
        for u in np.sort(rng.uniform(.18, .38, rng.integers(*per_breath))):
            i = int((b + u) * 4 * FS)
            if events and i - events[-1] < .04 * FS:
                continue
            w = crackle(random_shape(rng) if varied else rng.choice(["coarse", "fine"])) * 10 ** ((crackle_db + rng.uniform(-3, 3)) / 20)
            ck[i:i + len(w)] += w
            events.append(i)
    # 心臟→背部的傳遞路徑：延遲、低通、隨呼吸變動 ±20%
    path = np.zeros(120)
    path[[28, 40, 63, 90]] = [1, -.45, .25, -.12]
    late = np.convolve(heart, path)[:n]
    if moving_path:
        other = np.zeros(120)
        other[[32, 47, 70, 98]] = [.8, .5, -.3, .2]
        mix = .5 + .5 * np.sin(2 * np.pi * t / 4.0)
        late = (1 - mix) * late + mix * np.convolve(heart, other)[:n]
    late = sosfilt(butter(1, 250, fs=FS, output="sos"), late)
    late *= (1 + .2 * np.sin(2 * np.pi * t / 4.0)) * (1 + .1 * smooth(rng, n, .3))
    late *= 10 ** (hlr_db / 20) / np.sqrt(np.mean(late ** 2))
    body = lung + ck + late                                  # 到達皮膚表面的聲音
    if gap_um:                                               # 貼片沒貼好：套上模擬 1 算出來的穿透頻率響應
        f = np.fft.rfftfreq(n, 1 / FS)
        body = np.fft.irfft(np.fft.rfft(body) * gap_response(f, gap_um * 1e-6), n)
    back = body + 10 ** (sensor_noise_db / 20) * rng.standard_normal(n)
    ref = heart + leak * (lung + ck) + 10 ** (ref_noise_db / 20) * rng.standard_normal(n)
    moving = np.zeros(n, bool)
    if motion:                                               # 摩擦造成的寬頻突波，每段 1.5 秒
        for s in (5.0, 13.5, 22.0):
            a, m = int((s + rng.uniform(-1, 1)) * FS), int(1.5 * FS)
            burst = bp(rng.standard_normal(m), 30, 1200, 2) * (rng.random(m // 40 + 1).repeat(40)[:m] ** 3) * np.hanning(m)
            back[a:a + m] += burst * 22 / np.abs(burst).max()
            moving[a:a + m] = True
    return dict(back=back, ref=ref, target=lung + ck, events=np.array(events, int), moving=moving, t=t)


def nlms(d, x, taps=192, mu=.05, reg=1.0):
    """d：主通道，x：參考通道；回傳誤差訊號（＝去掉心音後的肺音）。
    reg：正則化強度，以參考通道長期平均功率為單位。reg 太小時，濾波器會在兩次心音之間的安靜期亂學肺音。"""
    w, e, N = np.zeros(taps), np.zeros_like(d), len(x)
    xr = np.concatenate([np.zeros(taps - 1), x])[::-1].copy()
    p = np.convolve(x ** 2, np.ones(taps))[:N] + reg * taps * np.mean(x ** 2)
    for i in range(N):
        u = xr[N - 1 - i:N - 1 - i + taps]
        e[i] = d[i] - w @ u
        w += (mu * e[i] / p[i]) * u
    return e


def process(sc, method, fc=100):
    """highpass+nlms：兩個通道都先高通再做 NLMS。心音能量集中在 100 Hz 以下，
    先高通等於粗略的預白化，讓濾波器把力氣花在真正和囉音重疊的頻帶。"""
    y, x = sc["back"], sc["ref"]
    if method == "raw":
        return y
    if method == "nlms":
        return nlms(y, x, 192, .03, 1.0)
    sos = butter(4, fc, "high", fs=FS, output="sos")
    y, x = sosfiltfilt(sos, y), sosfiltfilt(sos, x)
    return y if method == "highpass" else nlms(y, x, 128, .04, 5.0)


def heart_gate(found, sc, ratio=3.0):
    """心音閘控：偵測點附近，前胸參考通道若同時有高頻能量突起，就當成心音殘留而捨棄。"""
    r = bp(sc["ref"], 100, 800) ** 2
    r = np.convolve(r, np.ones(80) / 80, "same")
    base, lag = np.median(r), int(.012 * FS)                 # 心音先到前胸，再到背部（約 7–22 ms）
    keep = [f for f in found if r[max(0, f - lag - 60):f + 20].max() < ratio * base]
    return np.array(keep, int)


def detect(y, k):
    """匹配濾波：和粗、細兩種囉音樣板做相關，超過附近 1 秒雜訊水準（MAD）k 倍就算一個囉音。"""
    z, h, best = bp(y, 120, 1500), FS // 10, np.zeros(len(y))
    for kind in CRACKLES:
        tpl = bp(np.pad(crackle(kind), 200), 120, 1500)[180:-150]
        c = np.convolve(z, tpl[::-1] / np.linalg.norm(tpl), "same")
        blk = np.abs(c[:len(c) // h * h]).reshape(-1, h)
        med = np.array([np.median(blk[max(0, i - 5):i + 6]) for i in range(len(blk))]).repeat(h)
        med = np.concatenate([med, np.full(len(c) - len(med), med[-1])]) / .6745
        best = np.maximum(best, np.abs(c) / med)
    order, out = np.argsort(-best)[: int((best > k).sum())], []
    taken = np.zeros(len(y), bool)
    for i in order:                                          # 40 ms 內只留最高峰
        if not taken[i]:
            out.append(i)
            taken[max(0, i - FS // 25):i + FS // 25] = True
    return np.sort(np.array(out, int))


def score(found, truth, tol=.015):
    used, tp = set(), 0
    for e in truth:
        c = [j for j, f in enumerate(found) if j not in used and abs((f - e) / FS - .004) <= tol]
        if c:
            used.add(c[0]); tp += 1
    return np.array([tp, len(found) - tp, len(truth) - tp])


def f1(c):
    return 2 * c[0] / max(1, 2 * c[0] + c[1] + c[2])


def snr_db(y, target, skip=4):
    """只看 150–1200 Hz（囉音所在頻帶），並跳過前 4 秒的收斂期。"""
    a, b = bp(target, 150, 1200)[skip * FS:], bp(y, 150, 1200)[skip * FS:]
    return 10 * np.log10(np.mean(a ** 2) / np.mean((b - a) ** 2))


def names():
    return sorted(p.stem for p in DATA.glob("a0*.wav"))


def run_one(job):
    """一段錄音跑完所有方法。kind：wet 有囉音、dry 沒有囉音、motion 有囉音又晃動。"""
    name, seed, hlr, kind = job
    sc = scene(name, seed, hlr_db=hlr, motion=kind == "motion", wet=kind != "dry")
    mv, ev, snr, c = sc["moving"], sc["events"], {}, {}
    for m in METHODS:
        y = process(sc, m)
        snr[m] = snr_db(y, sc["target"])
        for k in KS:
            f = detect(y, k)
            c[m, k] = score(f, ev)
            if m == METHODS[-1]:
                for r in RATIOS:
                    g = heart_gate(f, sc, r)
                    c[GATED, (k, r)] = score(g, ev)
                    if mv.any():                             # IMU 判定晃動的時段整段不計分
                        c["imu", (k, r)] = score(g[~mv[g]], ev[~mv[ev]])
    snr[GATED] = snr[METHODS[-1]]
    return job, snr, c


def summary(c):
    tp, fp, fn = c
    return dict(sensitivity=round(tp / (tp + fn), 3), ppv=round(tp / max(1, tp + fp), 3), f1=round(f1(c), 3),
                tp=int(tp), fp=int(fp), fn=int(fn))


def main(workers=4):
    from concurrent.futures import ProcessPoolExecutor
    N, out, minutes = names(), {}, DUR / 60
    tune, test = set(N[:8]), set(N[8:])
    jobs = [(n, i, h, "wet") for i, n in enumerate(N) for h in (10, 20)]
    jobs += [(n, 50 + i, h, "dry") for i, n in enumerate(N) if n in test for h in (10, 20)]
    jobs += [(n, 100 + i, 10, "motion") for i, n in enumerate(N) if n in test]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(run_one, jobs, chunksize=2))

    def total(key, group, kind="wet", hlr=(10, 20)):
        return sum(c[key] for (n, _, h, kd), _, c in res if n in group and kd == kind and h in hlr)

    for m in (*METHODS, GATED):
        grid = [(k, r) for k in KS for r in RATIOS] if m == GATED else KS
        p = max(grid, key=lambda q: f1(total((m, q), tune)))
        out[m] = {"parameter": p}
        for h in (10, 20):
            snr = np.array([s[m] for (n, _, hh, kd), s, _ in res if n in test and kd == "wet" and hh == h])
            wet = np.array([c[m, p][:2].sum() for (n, _, hh, kd), _, c in res if n in test and kd == "wet" and hh == h]) / minutes
            dry = np.array([c[m, p][1] for (n, _, hh, kd), _, c in res if kd == "dry" and hh == h]) / minutes
            auc = np.mean([(a > b) + .5 * (a == b) for a in wet for b in dry])
            out[m][f"hlr{h}"] = dict(snr_db=round(snr.mean(), 1), snr_sd=round(snr.std(ddof=1), 1), **summary(total((m, p), test, hlr=(h,))),
                                     ppv_with_dry=round(float(total((m, p), test, hlr=(h,))[0] / max(1, total((m, p), test, hlr=(h,))[:2].sum() + total((m, p), test, "dry", (h,))[1])), 3),
                                     per_min_wet=np.round(wet, 1).tolist(), per_min_dry=np.round(dry, 1).tolist(), auc_recording=round(auc, 3))
    p = out[GATED]["parameter"]
    out["motion"] = {"no_imu": summary(total((GATED, p), test, "motion")), "imu_gate": summary(total(("imu", p), test, "motion"))}
    out["n"] = {"tune": len(tune), "test": len(test), "seconds_each": DUR}
    save_json("heart_lung", out)
    return out


if __name__ == "__main__":
    for k, v in main().items():
        print(k, v)
