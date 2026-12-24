"""模擬 2：扇形全像透鏡產生的聲學渦旋（重現 Heo et al., 2023 的設計）。

以 Rayleigh 積分計算 2 MHz 聚焦探頭（孔徑 18 mm、曲率半徑 20 mm、中心孔 3 mm）在焦平面的聲壓。
透鏡只當成相位板：phase = 2πf·h·(1/c_PDMS − 1/c_water)，不計 PDMS 的衰減與界面反射。
"""
import numpy as np
from common import save_json

F, C_W, C_P = 2e6, 1480.0, 1076.0
D, R, HOLE = 18e-3, 20e-3, 3e-3
DESIGN = np.array([0, 491, 982, 1473]) * 1e-6      # 論文的設計厚度
MEASURED = np.array([0, 500, 1050, 1570]) * 1e-6   # 論文實際量到的平均厚度


def lens_phase(h):
    return 2 * np.pi * F * np.asarray(h) * (1 / C_P - 1 / C_W)


def sources(step=0.2e-3):
    """球面探頭上的點源（z=0 在焦點，探頭在 -z 側），回傳座標、面積權重、扇區編號。"""
    a0, a1 = np.arcsin(HOLE / 2 / R), np.arcsin(D / 2 / R)
    pts, w, sec = [], [], []
    n = int(np.ceil((a1 - a0) * R / step))
    for a in a0 + (np.arange(n) + .5) * (a1 - a0) / n:
        m = 4 * int(np.ceil(2 * np.pi * R * np.sin(a) / step / 4))
        p = (np.arange(m) + .5) * 2 * np.pi / m
        pts.append(np.c_[R * np.sin(a) * np.cos(p), R * np.sin(a) * np.sin(p), np.full(m, -R * np.cos(a))])
        w.append(np.full(m, R * np.sin(a) * 2 * np.pi / m * R * (a1 - a0) / n))
        sec.append((p // (np.pi / 2)).astype(int))
    return np.concatenate(pts), np.concatenate(w), np.concatenate(sec)


def field(h, xyz, src=None):
    s, w, sec = src or sources()
    amp = w * np.exp(1j * lens_phase(h)[sec])
    k, out = 2 * np.pi * F / C_W, np.empty(len(xyz), complex)
    for i in range(0, len(xyz), 400):
        r = np.linalg.norm(xyz[i:i + 400, None, :] - s[None], axis=2)
        out[i:i + 400] = (np.exp(1j * k * r) / r) @ amp
    return np.abs(out)


def focal_plane(h, half=2.5e-3, n=81, src=None):
    x = np.linspace(-half, half, n)
    X, Y = np.meshgrid(x, x)
    return x, field(h, np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)], src).reshape(n, n)


def null_ratio(err_sigma, n=20000, seed=0):
    """厚度誤差（相對標準差）→ 中心聲壓 / 無透鏡焦點聲壓。焦點處四扇區貢獻相等，可直接相加。"""
    rng = np.random.default_rng(seed)
    h = DESIGN * (1 + err_sigma * rng.standard_normal((n, 4)))
    return np.abs(np.exp(1j * lens_phase(h)).mean(axis=1))


def main():
    src = sources()
    x, plain = focal_plane(np.zeros(4), src=src)
    _, ideal = focal_plane(DESIGN, src=src)
    _, meas = focal_plane(MEASURED, src=src)
    c, ref = len(x) // 2, plain.max()
    def stats(p):
        iy, ix = np.unravel_index(p.argmax(), p.shape)
        return {"center_over_peak": round(float(p[c, c] / p.max()), 4), "peak_over_plain_focus": round(float(p.max() / ref), 3),
                "peak_radius_mm": round(float(np.hypot(x[ix], x[iy]) * 1e3), 2)}
    out = {"phase_step_deg": round(float(np.degrees(lens_phase(DESIGN)[1])), 1), "design": stats(ideal), "measured_thickness": stats(meas),
           "center_vs_error": {f"{int(e*100)}%": {"median": round(float(np.median(null_ratio(e))), 3), "p95": round(float(np.quantile(null_ratio(e), .95)), 3)} for e in (.02, .05, .07, .10, .20)}}
    save_json("vortex.json", out)
    return out, x, plain, ideal, meas


if __name__ == "__main__":
    print(main()[0])
