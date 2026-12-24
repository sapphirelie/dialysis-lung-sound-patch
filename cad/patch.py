"""雙通道肺音貼片的參數化 CAD（CadQuery）。輸出每個零件與組裝的 STEP（Creo、SolidWorks、Fusion 都能開）以及 STL。
單位 mm。座標：z = 0 是皮膚面，往上是外側。尺寸是概念設計值，還沒做過實體。
"""
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).parent / "out"
P = dict(ring_od=46, ring_id=17, ring_t=.8,                  # 矽膠黏貼環
         pad_d=16.4, pad_t=1.8,                              # 聲學耦合墊：比黏貼環凸 1.0 mm，確保壓到皮膚
         film_d=19, film_t=.11,                              # PVDF 壓電薄膜（含電極）
         frame_od=34, frame_id=19.4, frame_t=1.6,            # 支撐環：固定薄膜邊緣
         pcb_d=35, pcb_t=.4,                                 # 柔性電路板
         bat=(20, 15, 3.0),                                  # 可充電鋰聚合物電池
         shell_od=40, shell_h=8.2, shell_t=1.2)              # 矽膠外殼


def z_levels(p=P):
    """每個零件底面的 z。耦合墊的 1.0 mm 凸出量在貼上後被皮膚吸收，所以墊底是 −1.0。"""
    z = {"ring": 0.0, "pad": p["ring_t"] - p["pad_t"]}
    z["film"] = p["ring_t"]
    z["frame"] = p["ring_t"]
    z["pcb"] = z["frame"] + p["frame_t"]
    z["battery"] = z["pcb"] + p["pcb_t"] + 1.1               # 電池底下留 1.1 mm 給晶片
    z["shell"] = p["ring_t"]
    return z


def parts(p=P):
    z, wp = z_levels(p), lambda h: cq.Workplane("XY").workplane(offset=h)
    ring = wp(z["ring"]).circle(p["ring_od"] / 2).circle(p["ring_id"] / 2).extrude(p["ring_t"])
    tab = wp(z["ring"]).center(p["ring_od"] / 2, 0).rect(9, 8).extrude(p["ring_t"]).edges("|Z").fillet(2.5)
    ring = ring.union(tab.cut(wp(z["ring"]).circle(p["ring_id"] / 2).extrude(p["ring_t"])))   # 撕除耳片，避免撕傷老人皮膚
    pad = wp(z["pad"]).circle(p["pad_d"] / 2).extrude(p["pad_t"]).faces("<Z").edges().fillet(.6)
    film = wp(z["film"]).circle(p["film_d"] / 2).extrude(p["film_t"])
    frame = wp(z["frame"]).circle(p["frame_od"] / 2).circle(p["frame_id"] / 2).extrude(p["frame_t"])
    frame = frame.cut(wp(z["frame"]).center(p["frame_od"] / 2 - 4, 0).rect(9, 3).extrude(p["frame_t"]))   # 薄膜引線槽
    pcb = wp(z["pcb"]).circle(p["pcb_d"] / 2).extrude(p["pcb_t"])
    top = z["pcb"] + p["pcb_t"]
    chips = {"ADC": (-11.5, 4, 4, 4, .9), "BLE": (-11.5, -4, 5, 6, .9), "IMU": (11.5, 0, 3, 2.5, .9), "AFE": (0, 11.5, 3, 3, .9)}
    ics = {n: wp(top).center(x, y).rect(w, d).extrude(h) for n, (x, y, w, d, h) in chips.items()}
    passive = [(-6.5 + 2.2 * i, 11, 1.0, .5) for i in range(2)] + [(6 + 1.6 * i, 10.5, .5, 1.0) for i in range(3)] + [(-4 + 2.0 * i, -10.5, 1.0, .5) for i in range(5)]
    rc = wp(top).pushPoints([(x, y) for x, y, *_ in passive]).rect(1.0, .6).extrude(.5)
    ant = wp(top).center(0, -13.8).rect(11, .5).extrude(.05)                                    # 2.4 GHz 蛇形天線
    for i in range(5):
        ant = ant.union(wp(top).center(-4.8 + 2.4 * i, -14.6).rect(.5, 1.8).extrude(.05))
    ics.update(passives=rc, antenna=ant)
    bat = wp(z["battery"]).rect(*p["bat"][:2]).extrude(p["bat"][2]).edges("|Z").fillet(1.5)
    H, t, R = p["shell_h"], p["shell_t"], p["shell_od"] / 2
    shell = wp(z["shell"]).circle(R).extrude(H).faces(">Z").edges().fillet(2.6)
    shell = shell.cut(wp(z["shell"]).circle(R - t).extrude(H - t).faces(">Z").edges().fillet(1.6))
    return {"adhesive_ring": ring, "coupling_pad": pad, "pvdf_film": film, "support_frame": frame,
            "flex_pcb": pcb, **{f"ic_{k.lower()}": v for k, v in ics.items()}, "battery": bat, "shell": shell}


COLORS = {"adhesive_ring": "#e8d9c0", "coupling_pad": "#8fbcd4", "pvdf_film": "#d9b24c", "support_frame": "#9aa5b1",
          "flex_pcb": "#3f7d5b", "battery": "#c3c9d0", "shell": "#dfe6ec"}


def interference(ps):
    """任兩個零件重疊的體積（mm³）。設計正確時應該全部是 0。"""
    names, bad = list(ps), {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = ps[a].intersect(ps[b]).val()
            vol = v.Volume() if v is not None and hasattr(v, "Volume") else 0
            if vol > 1e-3:
                bad[a, b] = round(vol, 3)
    return bad


def cutaway(ps):
    """切掉 y < 0 的一半，用來畫立體剖面圖。"""
    knife = cq.Workplane("XY").box(200, 100, 200).translate((0, -50, 0))
    return {n: s.cut(knife) for n, s in ps.items()}


def main():
    OUT.mkdir(exist_ok=True)
    ps = parts()
    asm = cq.Assembly(name="lung_sound_patch")
    for n, s in ps.items():
        c = COLORS.get(n, "#22303c")
        asm.add(s, name=n, color=cq.Color(*[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
        if not n.startswith("ic_"):
            cq.exporters.export(s, str(OUT / f"{n}.step"))
        cq.exporters.export(s, str(OUT / f"{n}.stl"), tolerance=.03, angularTolerance=.1)
    asm.export(str(OUT / "patch_assembly.step"))
    vol = {n: round(s.val().Volume() if hasattr(s.val(), "Volume") else 0, 1) for n, s in ps.items()}
    rho = {"adhesive_ring": 1.1, "coupling_pad": 1.1, "pvdf_film": 1.78, "support_frame": 1.2, "flex_pcb": 1.6, "battery": 2.2, "shell": 1.1}
    g = sum(v * rho.get(n, 2.0) / 1000 for n, v in vol.items())
    box = asm.toCompound().BoundingBox()
    print("volumes mm3", vol); print("mass g ~", round(g, 1)); print("bbox", round(box.xlen, 1), round(box.ylen, 1), round(box.zlen, 1))
    print("interference", interference(ps))


if __name__ == "__main__":
    main()
