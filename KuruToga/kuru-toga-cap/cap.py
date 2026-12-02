"""Колпачок для механического карандаша Kuru Toga: надевается на шток с ластиком, ластик уходит внутрь.

Колпачок полый, открыт с одного конца. Стенка -- одна линия сопла (WALL), донышко BOTTOM.
Печатается донышком на стол, открытым концом вверх, без поддержек.

Края скруглены, чтобы не резали палец:
- донышко: скос 45° у стола (печатается без провисания), дальше плавное скругление R1 в боковую стенку;
- открытый край: валик-утолщение со скруглённой наружной кромкой и фаской-заходом внутри.
  Валик ещё и удобно поддевать пальцем, когда снимаете колпачок.
Модель -- тело вращения профиля (r, z), так скругления строятся надёжно даже на тонкой стенке.
"""

import math
import pathlib

import cadquery as cq

OUT = pathlib.Path(__file__).parent / "out"

# --- исходные данные ---------------------------------------------------------------------------
SHAFT_D = 5.7        # наружный диаметр того, на что надевается колпачок, мм (замер)
H = 12.0             # высота колпачка, мм
# --- стенки ------------------------------------------------------------------------------------
WALL = 0.45          # стенка в одну линию (сопло 0.4): слайсер положит ровно одну линию
BOTTOM = 1.0         # толщина донышка, мм
# --- скругления --------------------------------------------------------------------------------
BASE_R = 1.0         # скругление донышка в боковую стенку
BASE_CH = 0.4        # высота скоса 45° у стола под скруглением
RIM_W = 0.4          # насколько валик на открытом крае выступает наружу
RIM_H = 1.6          # высота валика (без скоса-перехода 45° под ним)
RIM_R = 0.4          # скругление наружной кромки валика
LEAD_IN = 0.3        # фаска-заход внутри на открытом крае
# --- посадка -----------------------------------------------------------------------------------
# Ø5.80 (зазор 0.10) оказался слишком тугим: надевается, но снимается с трудом.
FITS = (5.85, 5.90, 5.95, 6.00)
MAIN_FIT = 5.90      # с этого начинать


def profile(fit_d: float) -> list:
    """Замкнутый профиль половины сечения: список ('line'|'arc', точки) в координатах (r, z)."""
    ri = fit_d / 2
    ro = ri + WALL
    rl = ro + RIM_W
    s45 = math.sin(math.pi / 4)
    # скругление донышка: дуга 45° от скоса до вертикальной стенки
    c_base = (ro - BASE_R, BASE_CH + BASE_R * s45)
    a0 = (ro - BASE_R * (1 - s45), BASE_CH)
    a_mid = (c_base[0] + BASE_R * math.cos(math.radians(-22.5)), c_base[1] + BASE_R * math.sin(math.radians(-22.5)))
    a1 = (ro, c_base[1])
    z_rim = H - RIM_H
    # скругление наружной кромки валика: четверть окружности
    c_rim = (rl - RIM_R, H - RIM_R)
    r_mid = (c_rim[0] + RIM_R * s45, c_rim[1] + RIM_R * s45)
    return [
        ("line", (0, 0)),
        ("line", (a0[0] - BASE_CH, 0)),           # кромка на столе
        ("line", a0),                             # скос 45°
        ("arc", a_mid, a1),                       # скругление в стенку
        ("line", (ro, z_rim - RIM_W)),            # стенка
        ("line", (rl, z_rim)),                    # переход 45° к валику
        ("line", (rl, H - RIM_R)),
        ("arc", r_mid, (rl - RIM_R, H)),          # скругление валика
        ("line", (ri + LEAD_IN, H)),              # торец
        ("line", (ri, H - LEAD_IN)),              # фаска-заход
        ("line", (ri, BOTTOM)),                   # отверстие
        ("line", (0, BOTTOM)),                    # дно отверстия
    ]


def cap(fit_d: float) -> cq.Workplane:
    """Полый колпачок: внутри Ø fit_d на глубину H - BOTTOM, открыт сверху."""
    segs = profile(fit_d)
    wp = cq.Workplane("XZ").moveTo(*segs[0][1])
    for seg in segs[1:]:
        wp = wp.lineTo(*seg[1]) if seg[0] == "line" else wp.threePointArc(seg[1], seg[2])
    return wp.close().revolve(360, (0, 0, 0), (0, 1, 0))


def export(shape: cq.Workplane, name: str):
    # мелкая триангуляция: на Ø6 мм грубые грани заметно уменьшат посадочный диаметр
    cq.exporters.export(shape, str(OUT / f"{name}.stl"), tolerance=0.005, angularTolerance=0.05)
    cq.exporters.export(shape, str(OUT / f"{name}.step"))


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("cap_*"):
        old.unlink()
    lines = [f"Посадка на Ø{SHAFT_D} мм, высота {H} мм, донышко {BOTTOM} мм, глубина внутри {H - BOTTOM:.1f} мм, "
             f"стенка {WALL} мм", ""]
    for d in FITS:
        s = cap(d)
        assert s.val().isValid() and len(s.solids().vals()) == 1
        name = f"cap_fit{d:.2f}"
        export(s, name)
        bb = s.val().BoundingBox()
        lines.append(f"{name}.stl: внутри Ø{d:.2f} (зазор {d - SHAFT_D:+.2f}), снаружи Ø{d + 2 * WALL:.2f}, "
                     f"по валику Ø{bb.xlen:.2f}, высота {bb.zlen:.2f}, объём {s.val().Volume():.1f} мм³")
    text = "\n".join(lines) + "\n"
    (OUT / "dimensions.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
