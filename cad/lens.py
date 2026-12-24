"""四扇區 PDMS 全像透鏡（Heo et al., 2023 的設計厚度），輸出 STEP／STL。曲面簡化為平面。單位 mm。"""
import cadquery as cq
from patch import OUT

R, HOLE = 9.0, 1.5
THICKNESS = (0, .491, .982, 1.473)                           # 對應相位 0、π/2、π、3π/2；第 i 區沒有材料


def lens():
    body = None
    for i, h in enumerate(THICKNESS):
        if h:
            quarter = cq.Workplane("XY").box(R, R, h, centered=False).rotate((0, 0, 0), (0, 0, 1), 90 * i)
            sector = cq.Workplane("XY").circle(R).circle(HOLE).extrude(h).intersect(quarter)
            body = sector if body is None else body.union(sector)
    return body


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    s = lens()
    cq.exporters.export(s, str(OUT / "holographic_lens.step"))
    cq.exporters.export(s, str(OUT / "holographic_lens.stl"), tolerance=.01, angularTolerance=.05)
    area = 3.14159265 * (R ** 2 - HOLE ** 2) / 4
    print("volume", round(s.val().Volume(), 3), "expected", round(area * sum(THICKNESS), 3))
