"""Колпачок для механического карандаша Kuru Toga: надевается на шток с ластиком, ластик уходит внутрь.

Колпачок полый, открыт с одного конца. Стенка -- одна линия сопла (WALL), донышко BOTTOM.
Печатается донышком на стол, открытым концом вверх, без поддержек.
Есть вариант cap_2walls с более толстой стенкой (2 линии), если одна линия окажется хрупкой.
"""

import pathlib

import cadquery as cq

OUT = pathlib.Path(__file__).parent / "out"

# --- исходные данные ---------------------------------------------------------------------------
SHAFT_D = 5.7        # наружный диаметр того, на что надевается колпачок, мм (замер)
H = 12.0             # высота колпачка, мм
# --- печать ------------------------------------------------------------------------------------
WALL = 0.45          # стенка в одну линию (сопло 0.4): слайсер положит ровно одну линию
BOTTOM = 1.0         # толщина донышка, мм
CHAMFER = 0.3        # фаска на кромке донышка (стол), заодно гасит «слоновью ногу»
# Внутренние (посадочные) диаметры для подбора натяга: 5.70 -- самый тугой, 5.90 -- самый свободный.
FITS = (5.70, 5.75, 5.80, 5.85, 5.90)
MAIN_FIT = 5.80      # с этого начинать
WALL2 = 0.85         # стенка варианта cap_2walls (2 линии)


def cap(fit_d: float, wall: float = WALL) -> cq.Workplane:
    """Полый колпачок: внутри Ø fit_d на глубину H - BOTTOM, открыт сверху."""
    od = fit_d + 2 * wall
    body = (cq.Workplane("XY").circle(od / 2).extrude(H)
            .faces("<Z").edges().chamfer(CHAMFER))
    bore = cq.Workplane("XY").workplane(offset=BOTTOM).circle(fit_d / 2).extrude(H)
    return body.cut(bore)


def export(shape: cq.Workplane, name: str):
    # мелкая триангуляция: на Ø6 мм грубые грани заметно уменьшат посадочный диаметр
    cq.exporters.export(shape, str(OUT / f"{name}.stl"), tolerance=0.005, angularTolerance=0.05)
    cq.exporters.export(shape, str(OUT / f"{name}.step"))


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("cap_*"):
        old.unlink()
    lines = [f"Посадка на Ø{SHAFT_D} мм, высота {H} мм, донышко {BOTTOM} мм, глубина внутри {H - BOTTOM:.1f} мм", ""]
    variants = [(f"cap_fit{d:.2f}", d, WALL) for d in FITS] + [(f"cap_2walls_fit{MAIN_FIT:.2f}", MAIN_FIT, WALL2)]
    for name, d, wall in variants:
        s = cap(d, wall)
        export(s, name)
        bb = s.val().BoundingBox()
        lines.append(f"{name}.stl: внутри Ø{d:.2f} (зазор {d - SHAFT_D:+.2f}), стенка {wall:.2f}, "
                     f"снаружи Ø{bb.xlen:.2f}, высота {bb.zlen:.2f}, объём {s.val().Volume():.1f} мм³")
    text = "\n".join(lines) + "\n"
    (OUT / "dimensions.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
