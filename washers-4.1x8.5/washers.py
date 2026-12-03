"""
Шайбы 8.5 x 4.1 мм (под M4) разной толщины -- печать слоем 0.28 мм на Bambu Lab P1S.

Толщина задаётся в СЛОЯХ: 2, 3, 4 слоя по 0.28 мм = 0.56 / 0.84 / 1.12 мм.
По 2 шайбы каждой толщины, всего 6 штук.

Запуск:   python washers.py        -> файлы в ./out
  washer_<N>L_<T>mm.stl / .step   -- одна шайба каждой толщины
  plate_6pcs.3mf                  -- готовый стол P1S: все 6 шайб отдельными объектами
"""

from __future__ import annotations

import pathlib
import zipfile

import cadquery as cq

# =============================================================================
# ПАРАМЕТРЫ
# =============================================================================
OD = 8.5               # внешний диаметр, мм
ID = 4.1               # внутренний диаметр, мм
LAYER = 0.28           # высота слоя, мм
LAYERS = (2, 3, 4)     # толщины в слоях
QTY_EACH = 2           # штук каждой толщины
PITCH = 16.0           # шаг раскладки на столе, мм
BED = 256.0            # стол P1S 256 x 256 мм

OUT = pathlib.Path(__file__).parent / "out"


def washer(t: float) -> cq.Workplane:
    return cq.Workplane("XY").circle(OD / 2).circle(ID / 2).extrude(t)


def mesh(shape: cq.Shape):
    """Тесселяция со слиянием совпадающих вершин -- сетка получается замкнутой."""
    verts, tris = shape.tessellate(0.005, 0.1)
    index, uniq, remap = {}, [], []
    for v in verts:
        key = (round(v.x, 5), round(v.y, 5), round(v.z, 5))
        if key not in index:
            index[key] = len(uniq)
            uniq.append(key)
        remap.append(index[key])
    tris = [(remap[a], remap[b], remap[c]) for a, b, c in tris]
    return uniq, [t for t in tris if len(set(t)) == 3]


def write_3mf(path: pathlib.Path, objects: list[tuple[str, cq.Shape, float, float]]):
    """Простой 3MF: каждый предмет -- отдельный объект, расставлен на столе."""
    res, build = [], []
    for i, (name, shape, x, y) in enumerate(objects, start=1):
        verts, tris = mesh(shape)
        v = "".join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in verts)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        res.append(
            f'<object id="{i}" name="{name}" type="model"><mesh>'
            f"<vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>"
        )
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.3f} {y:.3f} 0"/>')
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        f'<resources>{"".join(res)}</resources><build>{"".join(build)}</build></model>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def main():
    OUT.mkdir(exist_ok=True)
    plate = []
    cx0 = BED / 2 - PITCH * (len(LAYERS) - 1) / 2
    cy0 = BED / 2 - PITCH * (QTY_EACH - 1) / 2
    for col, n in enumerate(LAYERS):
        t = round(n * LAYER, 3)
        w = washer(t)
        stem = f"washer_{n}L_{t:.2f}mm"
        cq.exporters.export(w, str(OUT / f"{stem}.stl"), tolerance=0.005, angularTolerance=0.1)
        cq.exporters.export(w, str(OUT / f"{stem}.step"))
        for row in range(QTY_EACH):
            plate.append((f"{stem}_{row + 1}", w.val(), cx0 + col * PITCH, cy0 + row * PITCH))
        print(f"{n} слоя: {t:.2f} мм  x{QTY_EACH}  -> {stem}.stl")
    write_3mf(OUT / "plate_6pcs.3mf", plate)
    print(f"Стол: {len(plate)} шт. -> plate_6pcs.3mf")


if __name__ == "__main__":
    main()
