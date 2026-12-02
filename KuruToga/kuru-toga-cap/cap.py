"""Колпачок-заглушка для механического карандаша Kuru Toga (закрывает ластик).

Печать в режиме «вазы» (spiral vase / spiralize): слайсер печатает модель одной стенкой в одну линию,
а нижние сплошные слои становятся донышком колпачка. Поэтому модель -- СПЛОШНОЙ цилиндр:
    наружный диаметр = внутренний (посадочный) + 2 × ширина линии.
Колпачок печатается донышком на стол, открытым концом вверх.

Для обычной печати (не ваза) есть вариант cap_2walls: полый, стенка в 2 линии.
"""

import pathlib

import cadquery as cq

OUT = pathlib.Path(__file__).parent / "out"

# --- исходные данные ---------------------------------------------------------------------------
SHAFT_D = 5.7        # наружный диаметр того, на что надевается колпачок, мм (замер)
H = 12.0             # высота колпачка, мм
# --- печать ------------------------------------------------------------------------------------
LINE_W = 0.42        # ширина линии наружной стенки в слайсере (Bambu/Prusa, сопло 0.4)
BOTTOM = 1.0         # толщина донышка = «нижние сплошные слои» в слайсере (5 × 0.2)
CHAMFER = 0.4        # фаска на кромке донышка (стол), заодно гасит «слоновью ногу»
# Посадочные внутренние диаметры для подбора натяга: 5.70 -- самый тугой, 5.90 -- самый свободный.
FITS = (5.70, 5.75, 5.80, 5.85, 5.90)
MAIN_FIT = 5.80      # с этого начинать
# --- вариант без вазы --------------------------------------------------------------------------
WALL2 = 2 * LINE_W   # стенка 2 линии


def cap_vase(fit_d: float) -> cq.Workplane:
    """Сплошной цилиндр для печати вазой. Внутри после печати будет Ø fit_d."""
    od = fit_d + 2 * LINE_W
    return (cq.Workplane("XY").circle(od / 2).extrude(H)
            .faces("<Z").edges().chamfer(CHAMFER))


def cap_2walls(fit_d: float) -> cq.Workplane:
    """Полый колпачок для обычной печати: стенка WALL2, донышко BOTTOM."""
    od = fit_d + 2 * WALL2
    body = (cq.Workplane("XY").circle(od / 2).extrude(H)
            .faces("<Z").edges().chamfer(CHAMFER))
    bore = (cq.Workplane("XY").workplane(offset=BOTTOM).circle(fit_d / 2).extrude(H)
            .faces(">Z").edges().chamfer(0.25))  # фаска-заход на открытом торце
    return body.cut(bore)


def vase_print_preview(fit_d: float) -> cq.Workplane:
    """Как колпачок выглядит ПОСЛЕ печати вазой (для картинок и проверки размеров)."""
    bore = cq.Workplane("XY").workplane(offset=BOTTOM).circle(fit_d / 2).extrude(H)
    return cap_vase(fit_d).cut(bore)


def export(shape: cq.Workplane, name: str):
    # мелкая триангуляция: на Ø6 мм грубые грани заметно уменьшат посадочный диаметр
    cq.exporters.export(shape, str(OUT / f"{name}.stl"), tolerance=0.005, angularTolerance=0.05)
    cq.exporters.export(shape, str(OUT / f"{name}.step"))


def main():
    OUT.mkdir(exist_ok=True)
    lines = [f"Посадка на Ø{SHAFT_D} мм, высота {H} мм, линия {LINE_W} мм, донышко {BOTTOM} мм", ""]
    for d in FITS:
        name = f"cap_vase_fit{d:.2f}"
        export(cap_vase(d), name)
        bb = cap_vase(d).val().BoundingBox()
        lines.append(f"{name}.stl: наружный Ø{bb.xlen:.2f}, высота {bb.zlen:.2f}; внутри после печати Ø{d:.2f} "
                     f"(зазор {d - SHAFT_D:+.2f} по диаметру), глубина {H - BOTTOM:.1f}")
    name = f"cap_2walls_fit{MAIN_FIT:.2f}"
    s = cap_2walls(MAIN_FIT)
    export(s, name)
    bb = s.val().BoundingBox()
    lines.append(f"{name}.stl: наружный Ø{bb.xlen:.2f}, высота {bb.zlen:.2f}; внутри Ø{MAIN_FIT:.2f}, "
                 f"стенка {WALL2:.2f}, глубина {H - BOTTOM:.1f}")
    text = "\n".join(lines) + "\n"
    (OUT / "dimensions.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
