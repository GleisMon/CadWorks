"""
Низкий барабан с кнопкой: корпус, крышка на резьбе, спираль LED-ленты, аккумулятор 18650.
Модель на CadQuery, экспорт STEP (для Fusion) и STL.

Концепция:
  * кнопка стоит на верхней пластине, гайка M24x2 изнутри;
  * верхняя пластина 4 мм полупрозрачная, бобышка 12 мм под резьбу кнопки;
  * LED-лента: одна спираль от верхней поверхности вниз, шаг 14 мм
    (10 мм лента + 4 мм клея), 3 витка;
  * снизу крышка на наружной резьбе (спигот), фаски 2 мм сверху и снизу;
  * два штифта Ø3.3 × 4.2 на нижней стороне фланца кнопки входят
    в отверстия Ø3.4 в верхней пластине;
  * ложемент (основание) стоит на нижней крышке, без штифтов;
  * аккумулятор 18650 лежит сбоку от кнопки и клеится на основание ложемента.

Имена деталей в STEP латиницей: кириллица в STEP ломается в Fusion.

Оси: Z вверх (к кнопке), X и Y в плоскости стола. Дно крышки на Z = 0.
Все размеры в миллиметрах.

Запуск:  python drum_button.py   -> файлы в ./out
"""

from __future__ import annotations

import pathlib

import cadquery as cq

# =============================================================================
# ПАРАМЕТРЫ
# =============================================================================

# --- Корпус ---
R_OUT = 58.0            # наружный радиус (Ø116)
WALL = 3.0              # стенка
R_IN = R_OUT - WALL     # внутренний радиус стенки (55)
H_BODY_TOP = 71.0       # верх верхней пластины (без кнопки)
TOP_PLATE = 4.0         # толщина верхней пластины
Z_COVER_TOP = 10.0      # верх нижней крышки = низ корпуса
THREAD_LEN = 15.0       # длина резьбового зацепления (спигот)
CHAMFER = 2.0           # фаски сверху и снизу

# --- Резьба крышки (спигот Ø107 внутри женской резьбы) ---
R_THREAD_OUT = 53.5     # наружный радиус спигота = внутренний радиус женской резьбы
R_THREAD_IN = 50.5      # внутренний радиус спигота (толщина 3)

# --- Бобышка под кнопку ---
R_BOSS_OUT = 16.0       # бобышка 12 мм
BOSS_H = 12.0
R_HOLE = 12.5           # отверстие Ø25 под резьбу M24

# --- Кнопка (замеры по чертежу) ---
R_FLANGE_BASE = 30.4    # Ø60.8 внизу
R_FLANGE_TOP = 27.7     # Ø55.3 вверху
FLANGE_H = 10.0
LENS_R = 25.95          # Ø51.9
LENS_H = 4.4
THREAD_R = 12.0         # M24x2
THREAD_LEN_BTN = 30.5   # резьба под фланцем
SWITCH_W, SWITCH_D, SWITCH_H = 37.7, 20.0, 17.5
SWITCH_TOP_DEPTH = 30.5  # от верхней поверхности фланца до верха корпуса переключателя

# --- Гайка M24x2 (под бобышкой) ---
NUT_R, NUT_H, NUT_HOLE_R = 15.0, 5.0, 12.0

# --- LED-лента: спираль ---
STRIP_W = 10.0          # высота ленты по стенке
STRIP_T = 1.8           # толщина ленты (радиально)
PITCH = 14.0            # шаг спирали: 10 мм лента + 4 мм клея
TURNS = 3               # 3 витка = 42 мм по высоте
STRIP_R = R_IN - STRIP_T / 2   # осевая линия ленты на стенке
Z_SPIRAL_BOTTOM = 20.0  # низ спирали (центр ленты самого нижнего витка)

# --- Два штифта на нижней стороне фланца кнопки (замер: наружные края 40.9 мм) ---
PIN_D, PIN_H = 3.3, 4.2
HOLE_D = 3.4            # отверстие в верхней пластине с зазором
PIN_X, PIN_Y = 18.8, 0.0    # центры: 37.6 мм, наружные края 40.9 мм
CLIP_R = 50.3              # ложемент обрезан по этому радиусу, чтобы не задевать резьбу крышки

# --- Аккумулятор 18650 и ложемент ---
BAT_D, BAT_L = 18.0, 65.0
HOLD_L, HOLD_W, HOLD_T = 66.0, 22.0, 4.0   # основание ложемента
HOLD_Y = 28.0           # смещение ложемента и аккумулятора от центра (мимо корпуса переключателя)
GLUE_GAP = 0.2          # слой клея под аккумулятором

# --- Платы (упрощённо, для проверки места) ---
D1_MINI = (26.0, 32.0, 1.6, (0.0, -28.0))
TP4056 = (26.0, 17.0, 1.6, (27.0, -21.5))
BOOST = (26.0, 17.0, 1.6, (-27.0, -21.5))

# Основание ложемента стоит на крышке
Z_HOLD_BOTTOM = Z_COVER_TOP
Z_HOLD_TOP = Z_HOLD_BOTTOM + HOLD_T
Z_BAT_CENTER = Z_HOLD_TOP + GLUE_GAP + BAT_D / 2


# =============================================================================
# ГЕОМЕТРИЯ
# =============================================================================

def revolve_profile(points: list[tuple[float, float]]) -> cq.Workplane:
    """Тело вращения из контура (r, z) вокруг оси Z."""
    return cq.Workplane("XZ").polyline(points).close().revolve(360, (0, 0, 0), (0, 1, 0))


def make_body() -> cq.Workplane:
    """Корпус: стенка, верхняя пластина с бобышкой, женская резьба внизу."""
    c = CHAMFER
    pts = [
        (0, H_BODY_TOP),                                  # центр верхней пластины
        (R_OUT - c, H_BODY_TOP),                          # верхний край
        (R_OUT, H_BODY_TOP - c),                          # фаска сверху
        (R_OUT, Z_COVER_TOP),                             # наружная стенка
        (R_THREAD_OUT, Z_COVER_TOP),                      # низ корпуса
        (R_THREAD_OUT, Z_COVER_TOP + THREAD_LEN),         # женская резьба вверх
        (R_IN, Z_COVER_TOP + THREAD_LEN),                 # выход в полость
        (R_IN, H_BODY_TOP - TOP_PLATE),                   # стенка полости вверх
        (R_BOSS_OUT, H_BODY_TOP - TOP_PLATE),             # низ пластины
        (R_BOSS_OUT, H_BODY_TOP - BOSS_H),                # бобышка вниз
        (0, H_BODY_TOP - BOSS_H),                         # низ бобышки в центре
    ]
    body = revolve_profile(pts)
    hole = cq.Workplane("XY").workplane(offset=H_BODY_TOP - BOSS_H - 1).circle(R_HOLE).extrude(BOSS_H + 2)
    pin_holes = (
        cq.Workplane("XY").workplane(offset=H_BODY_TOP - PIN_H)
        .pushPoints([(PIN_X, PIN_Y), (-PIN_X, PIN_Y)])
        .circle(HOLE_D / 2).extrude(PIN_H + 1)
    )
    return body.cut(hole).cut(pin_holes)


def make_cover() -> cq.Workplane:
    """Нижняя крышка: диск Ø116 с фаской, спигот с наружной резьбой,
    два отверстия под штифты ложемента."""
    c = CHAMFER
    pts = [
        (0, 0),
        (R_OUT - c, 0),
        (R_OUT, c),
        (R_OUT, Z_COVER_TOP),
        (R_THREAD_OUT, Z_COVER_TOP),
        (R_THREAD_OUT, Z_COVER_TOP + THREAD_LEN),
        (R_THREAD_IN, Z_COVER_TOP + THREAD_LEN),
        (R_THREAD_IN, Z_COVER_TOP),
        (0, Z_COVER_TOP),
    ]
    return revolve_profile(pts)


def make_button() -> dict[str, cq.Workplane]:
    """Кнопка: фланец (конус), линза (купол), резьба и корпус переключателя."""
    z_base = H_BODY_TOP                       # фланец стоит на верхней пластине
    flange = cq.Workplane("XY").add(
        cq.Solid.makeCone(R_FLANGE_BASE, R_FLANGE_TOP, FLANGE_H, pnt=cq.Vector(0, 0, z_base))
    )
    z_lens_top = z_base + FLANGE_H + LENS_H
    # Сферический сегмент: высота LENS_H, радиус основания LENS_R
    sphere_r = (LENS_R ** 2 + LENS_H ** 2) / (2 * LENS_H)
    sphere_c = z_lens_top - sphere_r
    sphere = cq.Workplane("XY").add(
        cq.Solid.makeSphere(sphere_r, cq.Vector(0, 0, sphere_c), angleDegrees1=-90, angleDegrees2=90)
    )
    cyl = cq.Workplane("XY").workplane(offset=z_base + FLANGE_H).circle(LENS_R).extrude(LENS_H + 1)
    lens = sphere.intersect(cyl)

    thread = cq.Workplane("XY").add(
        cq.Solid.makeCylinder(THREAD_R, THREAD_LEN_BTN, pnt=cq.Vector(0, 0, z_base - THREAD_LEN_BTN))
    )
    switch = cq.Workplane("XY").box(SWITCH_W, SWITCH_D, SWITCH_H).translate(
        (0, 0, z_base - SWITCH_TOP_DEPTH - SWITCH_H / 2)
    )
    pins = (
        cq.Workplane("XY").workplane(offset=z_base - PIN_H)
        .pushPoints([(PIN_X, PIN_Y), (-PIN_X, PIN_Y)])
        .circle(PIN_D / 2).extrude(PIN_H)
    )
    return {"flange": flange, "lens": lens, "thread": thread, "switch": switch, "pins": pins}


def make_nut() -> cq.Workplane:
    z = H_BODY_TOP - BOSS_H - NUT_H
    return cq.Workplane("XY").workplane(offset=z).circle(NUT_R).circle(NUT_HOLE_R).extrude(NUT_H)


def make_led_spiral() -> cq.Workplane:
    """Одна спираль LED-ленты: прямоугольное сечение 1.8 × 10 мм, шаг 14 мм, 3 витка."""
    helix = cq.Wire.makeHelix(pitch=PITCH, height=PITCH * TURNS, radius=STRIP_R,
                              center=cq.Vector(0, 0, Z_SPIRAL_BOTTOM))
    z0 = Z_SPIRAL_BOTTOM
    x0, x1 = R_IN - STRIP_T, R_IN
    profile = cq.Wire.makePolygon(
        [
            cq.Vector(x0, 0, z0 - STRIP_W / 2),
            cq.Vector(x1, 0, z0 - STRIP_W / 2),
            cq.Vector(x1, 0, z0 + STRIP_W / 2),
            cq.Vector(x0, 0, z0 + STRIP_W / 2),
        ],
        close=True,
    )
    spiral = cq.Solid.sweep(profile, [], helix, makeSolid=True, isFrenet=True)
    return cq.Workplane("XY").add(spiral)


def make_holder() -> cq.Workplane:
    """Основание ложемента: плоская пластина, на неё клеится аккумулятор."""
    plate = (
        cq.Workplane("XY").workplane(offset=Z_HOLD_BOTTOM)
        .center(0, HOLD_Y).rect(HOLD_L, HOLD_W).extrude(HOLD_T)
    )
    clip = cq.Workplane("XY").workplane(offset=Z_HOLD_BOTTOM).circle(CLIP_R).extrude(HOLD_T)
    return plate.intersect(clip)


def make_battery() -> cq.Workplane:
    return cq.Workplane("XY").add(
        cq.Solid.makeCylinder(BAT_D / 2, BAT_L, pnt=cq.Vector(-BAT_L / 2, HOLD_Y, Z_BAT_CENTER),
                              dir=cq.Vector(1, 0, 0))
    )


def make_boards() -> list[cq.Workplane]:
    boards = []
    for (w, d, t, (x, y)) in (D1_MINI, TP4056, BOOST):
        b = (
            cq.Workplane("XY").workplane(offset=Z_COVER_TOP)
            .center(x, y).rect(w, d).extrude(t)
        )
        boards.append(b)
    return boards


# =============================================================================
# СБОРКА И ЭКСПОРТ
# =============================================================================

def build() -> cq.Assembly:
    asm = cq.Assembly(name="drum_button")

    asm.add(make_body(), name="body", color=cq.Color(0.9, 0.93, 0.96))
    asm.add(make_cover(), name="cover_bottom", color=cq.Color(0.72, 0.75, 0.8))

    btn = make_button()
    asm.add(btn["flange"], name="button_flange", color=cq.Color(0.78, 0.8, 0.82))
    asm.add(btn["lens"], name="button_lens", color=cq.Color(0.75, 0.9, 1.0))
    asm.add(btn["thread"], name="button_thread_M24", color=cq.Color(0.6, 0.63, 0.66))
    asm.add(btn["switch"], name="button_switch", color=cq.Color(0.37, 0.4, 0.43))
    asm.add(btn["pins"], name="button_pins", color=cq.Color(0.2, 0.2, 0.2))

    asm.add(make_nut(), name="nut_M24", color=cq.Color(0.49, 0.51, 0.54))
    asm.add(make_led_spiral(), name="led_strip_spiral_3turns", color=cq.Color(0.12, 0.42, 1.0))

    asm.add(make_holder(), name="holder_base", color=cq.Color(0.85, 0.78, 0.64))
    asm.add(make_battery(), name="battery_18650", color=cq.Color(0.24, 0.29, 0.34))

    for name, board in zip(["D1_mini", "TP4056", "boost_converter"], make_boards()):
        asm.add(board, name=name, color=cq.Color(0.37, 0.56, 0.29))

    return asm


def main() -> None:
    out = pathlib.Path(__file__).resolve().parent / "out"
    out.mkdir(exist_ok=True)

    asm = build()
    asm.save(str(out / "drum_button.step"))
    cq.exporters.export(cq.Workplane().add(asm.toCompound()), str(out / "drum_button.stl"))

    print("Сохранено:")
    print(" ", out / "drum_button.step")
    print(" ", out / "drum_button.stl")


if __name__ == "__main__":
    main()
