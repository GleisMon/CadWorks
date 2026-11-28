"""Flexi Factory Frog: closed magnet pockets for insertion during a print pause.

Magnet: D7.9 x 1.5 mm.  21 magnets: 4 per foot (toe pads) + 5 in the belly.

The original toe pads are only ~6.7 mm wide, so each toe gets a larger
"tree-frog" pad (D~9.9 mm) built around the pocket.  Pockets are aligned to
the layer grid so that, after the pause, the next layer bridges over them.

Usage:  python3 frog_magnets.py [first_layer_mm]   (default 0.28)
"""
import sys
import numpy as np
import shapely
import trimesh
import manifold3d as mf
from shapely.geometry import Point

HERE = __file__.rsplit("/", 1)[0] or "."
SRC = f"{HERE}/in/Flexi_Factory_Frog_Update.stl"

# ---- print / magnet parameters -------------------------------------------
LAYER = 0.28                     # layer height
FIRST = float(sys.argv[1]) if len(sys.argv) > 1 else 0.28  # first layer height
MAG_D, MAG_H = 7.9, 1.5
POCKET_D = 8.2                   # +0.3 mm: FDM holes shrink, magnet must drop in
FLOOR_LAYERS = 2                 # solid layers under the magnet (incl. first)
PAD_R = 4.95                     # new toe pad radius -> ~0.85 mm side wall
PAD_TOP = 4.9                    # dome apex = original toe pad apex
PAD_WALL_TOP = 2.7               # vertical pad wall up to here, then dome
MIN_GAP = 0.5                    # clearance kept to other (moving) bodies

# layer grid
z_floor = FIRST + (FLOOR_LAYERS - 1) * LAYER
n_pocket = int(np.ceil((MAG_H + 0.1) / LAYER))       # >=0.1 mm headroom
z_top = z_floor + n_pocket * LAYER
pause_layer = FLOOR_LAYERS + n_pocket + 1             # 1-based layer number
pause_layer_top = z_top + LAYER

# ---- positions (mm, model coords) -----------------------------------------
# toe pad centres found from the medial axis of the z=0.3 section, plus
# the palm centre of each foot (used for the outward direction)
FEET = {
    "FL": ((99.21, 99.30), [(89.61, 87.95), (82.61, 97.20), (90.56, 107.15), (106.26, 112.20)]),
    "FR": ((99.21, 151.75), [(89.56, 163.10), (82.56, 153.85), (90.61, 143.90), (106.31, 138.70)]),
    "HL": ((144.20, 81.34), [(146.65, 66.54), (135.12, 67.26), (132.75, 79.74), (138.80, 94.99)]),
    "HR": ((144.15, 169.75), [(146.65, 184.50), (135.15, 183.75), (132.65, 171.30), (138.80, 156.05)]),
}
BELLY = [(131.25, 119.26), (131.25, 131.76), (143.0, 119.51), (143.0, 131.51), (153.75, 125.51)]


def to_manifold(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                               tri_verts=np.asarray(tm.faces, np.uint32)))


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)


def section(tm, z):
    s = tm.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None:
        return shapely.Polygon()
    p, _ = s.to_2D(to_2D=np.eye(4))
    return shapely.union_all(p.polygons_full)


def pad_solid(x, y):
    """Revolved toe pad: vertical wall, then elliptical dome to PAD_TOP."""
    pts = [(0.0, 0.0), (PAD_R, 0.0), (PAD_R, PAD_WALL_TOP)]
    a, b = PAD_R, PAD_TOP - PAD_WALL_TOP
    for t in np.linspace(0, np.pi / 2, 24)[1:]:
        pts.append((a * np.cos(t), PAD_WALL_TOP + b * np.sin(t)))
    cs = mf.CrossSection([np.array(pts)])
    return mf.Manifold.revolve(cs, 96).translate((x, y, 0))


def pocket(x, y):
    return mf.Manifold.cylinder(z_top - z_floor, POCKET_D / 2, POCKET_D / 2, 96).translate((x, y, z_floor))


def main():
    src = trimesh.load(SRC)
    bodies = sorted(src.split(only_watertight=False), key=lambda b: -b.volume)
    print(f"bodies: {len(bodies)}")

    # which body owns a given xy point at the bed
    foot_sections = [section(b, 0.3) for b in bodies]

    def owner(pt):
        return next(i for i, s in enumerate(foot_sections) if s.contains(Point(pt)))

    out_bodies = [to_manifold(b) for b in bodies]
    report = []

    for name, (palm, toes) in FEET.items():
        fi = owner(palm)
        others = shapely.union_all([section(b, z) for i, b in enumerate(bodies) if i != fi
                                    for z in np.arange(0.1, PAD_TOP + 0.3, 0.4)])
        need = PAD_R + MIN_GAP
        for k, c in enumerate(toes):
            u = np.subtract(c, palm)
            u /= np.linalg.norm(u)
            # prefer pushing the pad 1 mm outward; if a neighbouring body is
            # too close, take the smallest shift that gives the clearance
            cands = [np.add(c, u * 1.0)]
            if others.distance(Point(cands[0])) < need:
                grid = [(np.hypot(dx, dy), (c[0] + dx, c[1] + dy))
                        for dx in np.arange(-3.0, 3.01, 0.1) for dy in np.arange(-3.0, 3.01, 0.1)
                        if np.hypot(dx, dy) <= 3.0]
                ok = [g for g in sorted(grid) if others.distance(Point(g[1])) >= need]
                if not ok:
                    raise SystemExit(f"{name} toe {k}: no room for pad")
                cands = [ok[0][1]]
            cx, cy = cands[0]
            gap = others.distance(Point(cx, cy)) - PAD_R
            report.append((f"{name}{k+1}", cx, cy, gap))
            out_bodies[fi] = (out_bodies[fi] + pad_solid(cx, cy)) - pocket(cx, cy)

    bi = owner(BELLY[0])
    belly_solid = shapely.intersection_all([section(bodies[bi], z)
                                            for z in np.arange(0.05, z_top + 1.0, 0.25)])
    for k, (x, y) in enumerate(BELLY):
        wall = belly_solid.boundary.distance(Point(x, y)) - POCKET_D / 2
        assert belly_solid.contains(Point(x, y)) and wall > 1.2, (k, wall)
        report.append((f"belly{k+1}", x, y, wall))
        out_bodies[bi] = out_bodies[bi] - pocket(x, y)

    # bodies must stay separate (print-in-place joints)
    for i in range(len(out_bodies)):
        for j in range(i + 1, len(out_bodies)):
            g0 = to_manifold(bodies[i]).min_gap(to_manifold(bodies[j]), 2.0)
            g1 = out_bodies[i].min_gap(out_bodies[j], 2.0)
            if g1 < min(g0, MIN_GAP) - 1e-3:
                raise SystemExit(f"bodies {i},{j}: gap {g0:.2f} -> {g1:.2f}")

    result = mf.Manifold.compose(out_bodies)  # disjoint bodies, no boolean needed
    tm = to_trimesh(result)
    tag = f"L{LAYER:.2f}_first{FIRST:.2f}".replace(".", "")
    path = f"{HERE}/out/frog_magnets_{tag}.stl"
    tm.export(path)

    print(f"pocket D{POCKET_D} z {z_floor:.2f}..{z_top:.2f}  (magnet top {z_floor + MAG_H:.2f})")
    print(f"PAUSE before layer #{pause_layer} (z {z_top:.2f} -> {pause_layer_top:.2f})")
    for r in report:
        print(f"  {r[0]:7s} x={r[1]:7.2f} y={r[2]:7.2f}  side clearance/wall={r[3]:.2f}")
    print("bodies out:", len(tm.split(only_watertight=False)), "watertight:", tm.is_watertight, "->", path)


if __name__ == "__main__":
    main()
