"""模擬 1：皮膚和感測器之間的空氣間隙，會讓肺音損失多少？

一維平面波、三層介質（組織 / 間隙層 / PVDF）的能量穿透率：
    T = 4 Z1 Z3 / [ (Z1+Z3)^2 cos^2(kd) + (Z2 + Z1 Z3 / Z2)^2 sin^2(kd) ]
兩端視為半無限介質、不計吸收與感測器共振，所以只拿來比較趨勢。
"""
import numpy as np
from common import save_json

C_AIR, Z_AIR = 343.0, 1.204 * 343.0        # 20 °C 空氣
Z_TISSUE = 1.54e6                          # 軟組織代表值 (Pa·s/m)
Z_PVDF = 2.7e6                             # Measurement Specialties, Piezo Film Sensors Technical Manual
C_PAD, Z_PAD = 1030.0, 1.07e6              # 矽膠耦合墊代表值


def transmission(f, d, z2, c2, z1=Z_TISSUE, z3=Z_PVDF):
    kd = 2 * np.pi * np.asarray(f, float) * d / c2
    return 4 * z1 * z3 / ((z1 + z3) ** 2 * np.cos(kd) ** 2 + (z2 + z1 * z3 / z2) ** 2 * np.sin(kd) ** 2)


def loss_db(f, d, z2=Z_AIR, c2=C_AIR):
    """相對於「完全貼合」(d=0) 多損失幾 dB。"""
    return 10 * np.log10(transmission(f, d, z2, c2) / transmission(f, 0.0, z2, c2))


def gap_response(f, d):
    """空氣間隙造成的振幅倍率（相對於完全貼合；只算大小，不算相位）。給 heart_lung.py 用。"""
    return np.sqrt(transmission(f, d, Z_AIR, C_AIR) / transmission(f, 0.0, Z_AIR, C_AIR))


def main():
    out = {f"air_{int(d*1e6)}um": {f"{f}Hz": round(float(loss_db(f, d)), 1) for f in (50, 100, 350, 650, 1000)}
           for d in (10e-6, 50e-6, 100e-6, 500e-6)}
    out["pad_1800um"] = {f"{f}Hz": round(float(loss_db(f, 1.8e-3, Z_PAD, C_PAD)), 3) for f in (50, 100, 350, 650, 1000)}
    save_json("coupling.json", out)
    return out


if __name__ == "__main__":
    print(main())
