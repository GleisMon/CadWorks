"""
Низкий барабан с кнопкой: корпус, крышка на резьбе, LED-лента, аккумулятор 18650.
Модель на CadQuery, экспорт STEP (для Fusion) и STL.

Концепция (по эскизам 6-9):
  * кнопка стоит на верхней пластине, гайка M24x2 изнутри;
  * верхняя пластина 4 мм полупрозрачная, бобышка 12 мм под резьбу кнопки;
  * LED-лента: три витка от верхней поверхности вниз, по 14 мм с клеем (42 мм);
  * снизу крышка на наружной резьбе (спигот), фаски 2 мм сверху и снизу;
  * аккумулятор 18650 лежит горизонтально в ложементе сбоку от кнопки;
  * ложемент стоит на двух столбиках Ø3.3 × 4.2 мм на крышке.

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
R_BOSS_OUT = 16.0       # бобышка 12 мм (ширина 3.5 от отверстия)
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

# --- LED-лента ---
STRIP_W = 10.0          # высота ленты по стенке
STRIP_T = 1.8           # толщина
TURNS = 3
TURN_PITCH = 14.0       # 10 мм лента + 4 мм клея (42 мм на три витка)
STRIP_TOP_OFFSET = 0.0  # первый виток начинается сразу под верхней пластиной

# --- Столбики на крышке ---
POST_D, POST_H = 3.3, 4.2
POST_X, POST_Y = 18.8, 30.0   # центры: 37.6 мм, наружные края 40.9 мм

# --- Аккумулятор 18650 и ложемент ---
BAT_D, BAT_L = 18.0, 65.0
HOLD_L, HOLD_W = 66.0, 22.0    # ложемент, с зазором по длине и ширине
HOLD_Y = POST_Y
HOLD_BASE_T = 4.0              # основание ложемента с отверстиями под столбики
HOLD_SADDLE_R = BAT_D / 2 + 0.5

# --- Платы (упрощённо, для проверки места) ---
D1_MINI = (26.0, 32.0, 1.6, (0.0, -28.0))
TP4056 = (26.0, 17.0, 1.6, (27.0, -21.5))
BOOST = (26.0, 17.0, 1.6, (-27.0, -21.5))

# Высота, на которой стоит аккумулятор (верх основания ложемента)
Z_HOLD_BASE = Z_COVER_TOP + POST_H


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
    return body.cut(hole)


def make_cover() -> cq.Workplane:
    """Нижняя крышка: диск Ø116 с фаской и спигот с наружной резьбой."""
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


def make_posts() -> cq.Workplane:
    """Два столбика Ø3.3 × 4.2 на крышке."""
    posts = (
        cq.Workplane("XY").workplane(offset=Z_COVER_TOP)
        .pushPoints([(POST_X, POST_Y), (-POST_X, POST_Y)])
        .circle(POST_D / 2).extrude(POST_H)
    )
    return posts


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
    sphere = cq.Workplane("XY").add(cq.Solid.makeSphere(sphere_r, cq.Vector(0, 0, sphere_c), angleDegrees1=-90, angleDegrees2=90))
    cyl = cq.Workplane("XY").workplane(offset=z_base + FLANGE_H).circle(LENS_R).extrude(LENS_H + 1)
    lens = sphere.intersect(cyl)

    thread = cq.Workplane("XY").add(
        cq.Solid.makeCylinder(THREAD_R, THREAD_LEN_BTN, pnt=cq.Vector(0, 0, z_base - THREAD_LEN_BTN))
    )
    switch = cq.Workplane("XY").box(SWITCH_W, SWITCH_D, SWITCH_H).translate(
        (0, 0, z_base - SWITCH_TOP_DEPTH - SWITCH_H / 2)
    )
    return {"flange": flange, "lens": lens, "thread": thread, "switch": switch}


def make_nut() -> cq.Workplane:
    z = H_BODY_TOP - BOSS_H - NUT_H
    return cq.Workplane("XY").workplane(offset=z).circle(NUT_R).circle(NUT_HOLE_R).extrude(NUT_H)


def make_led_rings() -> list[cq.Workplane]:
    """Три витка ленты: кольца по внутренней стенке, от верхней поверхности вниз."""
    rings = []
    for i in range(TURNS):
        z_top = H_BODY_TOP - TOP_PLATE - STRIP_TOP_OFFSET - i * TURN_PITCH
        z_bot = z_top - STRIP_W
        ring = (
            cq.Workplane("XY").workplane(offset=z_bot)
            .circle(R_IN).circle(R_IN - STRIP_T)
            .extrude(STRIP_W)
        )
        rings.append(ring)
    return rings


def make_holder() -> cq.Workplane:
    """Ложемент под 18650: основание с отверстиями под столбики и седло."""
    base = (
        cq.Workplane("XY").workplane(offset=Z_HOLD_BASE)
        .center(0, HOLD_Y).rect(HOLD_L, HOLD_W).extrude(HOLD_BASE_T)
    )
    holes = (
        cq.Workplane("XY").workplane(offset=Z_HOLD_BASE - 1)
        .pushPoints([(POST_X, POST_Y), (-POST_X, POST_Y)])
        .circle(POST_D / 2 + 0.2).extrude(HOLD_BASE_T + 2)
    )
    base = base.cut(holes)
    z_bat = Z_HOLD_BASE + HOLD_BASE_T + BAT_D / 2
    saddle_block = (
        cq.Workplane("XY").workplane(offset=Z_HOLD_BASE + HOLD_BASE_T)
        .center(0, HOLD_Y).rect(HOLD_L, HOLD_W).extrude(BAT_D + 4)
    )
    cut_cyl = cq.Workplane("XY").add(
        cq.Solid.makeCylinder(HOLD_SADDLE_R, HOLD_L + 2, pnt=cq.Vector(-HOLD_L / 2 - 1, HOLD_Y, z_bat), dir=cq.Vector(1, 0, 0))
    )
    saddle = saddle_block.cut(cut_cyl)
    return base.union(saddle)


def make_battery() -> cq.Workplane:
    z_bat = Z_HOLD_BASE + HOLD_BASE_T + BAT_D / 2
    return cq.Workplane("XY").add(
        cq.Solid.makeCylinder(BAT_D / 2, BAT_L, pnt=cq.Vector(-BAT_L / 2, HOLD_Y, z_bat), dir=cq.Vector(1, 0, 0))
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

    asm.add(make_body(), name="корпус", color=cq.Color(0.9, 0.93, 0.96))
    asm.add(make_cover(), name="крышка_нижняя", color=cq.Color(0.72, 0.75, 0.8))
    asm.add(make_posts(), name="столбики", color=cq.Color(0.2, 0.2, 0.2))

    btn = make_button()
    asm.add(btn["flange"], name="кнопка_фланец", color=cq.Color(0.78, 0.8, 0.82))
    asm.add(btn["lens"], name="кнопка_линза", color=cq.Color(0.75, 0.9, 1.0))
    asm.add(btn["thread"], name="кнопка_резьба", color=cq.Color(0.6, 0.63, 0.66))
    asm.add(btn["switch"], name="кнопка_переключатель", color=cq.Color(0.37, 0.4, 0.43))

    asm.add(make_nut(), name="гайка_M24", color=cq.Color(0.49, 0.51, 0.54))

    for i, ring in enumerate(make_led_rings(), start=1):
        asm.add(ring, name=f"лента_виток_{i}", color=cq.Color(0.12, 0.42, 1.0))

    asm.add(make_holder(), name="ложемент", color=cq.Color(0.85, 0.78, 0.64))
    asm.add(make_battery(), name="аккумулятор_18650", color=cq.Color(0.24, 0.29, 0.34))

    for name, board in zip(["D1_mini", "TP4056", "повышайка"], make_boards()):
        asm.add(board, name=name, color=cq.Color(0.37, 0.56, 0.29))

    return asm


def main() -> None:
    out = pathlib.Path(__file__).resolve().parent / "out"
    out.mkdir(exist_ok=True)

    asm = build()
    asm.save(str(out / "drum_button.step"))

    # Для быстрого просмотра: все тела в один STL
    cq.exporters.export(cq.Workplane().add(asm.toCompound()), str(out / "drum_button.stl"))

    print("Сохранено:")
    print(" ", out / "drum_button.step")
    print(" ", out / "drum_button.stl")


if __name__ == "__main__":
    main()
