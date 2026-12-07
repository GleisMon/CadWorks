"""Flexi Holding Cat (short + long): closed pockets for D9.9 x 2.5 mm magnets
that are dropped in during a print pause.

At 100 % the torso segments are nested shells (max inscribed circle ~D9.4),
so the only solid spot big enough is the chest/throat under the head,
between the front legs.  At 150 % there is also room in both hind thighs
(the hips are split by a slit between the hind legs, so a single centred
rear magnet does not fit; the pair stays symmetric, which keeps two cats
attracting belly to belly).

Each pocket lies fully inside solid material, so "body minus cylinder" is
simply the original mesh plus the cylinder's surface turned inside out
(a closed internal void).  This avoids touching the original mesh, whose
nose region is not manifold.

Usage:
  python3 cat_magnet.py 0.20                       # 100 %, chest only
  python3 cat_magnet.py 0.28 --scale 1.5 --model long \\
      --centers="-40,0;65.5,8;65.5,-8" --min-wall 1.4  # 150 %, chest + hips
Centres are in the scaled model's coordinates (x along the cat, head at -x).
"""
import argparse
import numpy as np
import shapely
import trimesh
import manifold3d as mf

HERE = __file__.rsplit("/", 1)[0] or "."
MODELS = {"short": "Flexi_Holding-Cat_v1.stl", "long": "Flexi_Holding-Cat_Long_v1.stl"}

LAYER = 0.28
MAG_D, MAG_H = 9.9, 2.5
POCKET_D = 10.2                 # +0.3 mm for the FDM hole shrink
FLOOR_LAYERS = 2

ap = argparse.ArgumentParser()
ap.add_argument("first", nargs="?", type=float, default=0.20, help="first layer height")
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--model", choices=["short", "long", "all"], default="all")
ap.add_argument("--centers", default="-26.5,0", help="pocket centres 'x,y;x,y'")
ap.add_argument("--min-wall", type=float, default=2.0)
args = ap.parse_args()

FIRST = args.first
z_floor = FIRST + (FLOOR_LAYERS - 1) * LAYER
n_pocket = int(np.ceil((MAG_H + 0.1) / LAYER))
z_top = z_floor + n_pocket * LAYER
pause_layer = FLOOR_LAYERS + n_pocket + 1


def wall_clearance(P, cx, cy):
    """Min distance from the pocket cylinder to any non-bed surface."""
    Q = P[np.abs(P[:, 0] - cx) < 20]
    d = Q - [cx, cy, 0]
    r = np.hypot(d[:, 0], d[:, 1])
    return np.sqrt(np.maximum(r - POCKET_D / 2, 0) ** 2 +
                   np.maximum(np.maximum(z_floor - Q[:, 2], Q[:, 2] - z_top), 0) ** 2).min()


def void_cylinder(cx, cy):
    cm = mf.Manifold.cylinder(z_top - z_floor, POCKET_D / 2, POCKET_D / 2, 128) \
        .translate((cx, cy, z_floor)).to_mesh()
    v = trimesh.Trimesh(cm.vert_properties[:, :3], cm.tri_verts)
    v.invert()                                      # inward normals -> cavity
    return v


def main():
    centers = [tuple(float(v) for v in c.split(",")) for c in args.centers.split(";")]
    tag = f"L{LAYER:.2f}_first{FIRST:.2f}".replace(".", "")
    stag = "" if args.scale == 1 else f"_{round(args.scale * 100)}"
    names = MODELS if args.model == "all" else {args.model: MODELS[args.model]}
    for name, fn in names.items():
        m = trimesh.load(f"{HERE}/in/{fn}", process=False)
        m.apply_scale(args.scale)
        m.apply_translation([0, 0, -m.bounds[0, 2]])  # model floats at z=0.5 -> put on bed
        P = np.vstack([m.vertices, m.triangles_center,
                       trimesh.sample.sample_surface(m, 3_000_000, seed=1)[0]])
        P = P[P[:, 2] > 0.02]
        s = m.section(plane_origin=[0, 0, (z_floor + z_top) / 2], plane_normal=[0, 0, 1])
        p, _ = s.to_2D(to_2D=np.eye(4))
        solid = shapely.union_all([g.buffer(0) for g in p.polygons_full])
        voids = []
        for cx, cy in centers:
            wall = wall_clearance(P, cx, cy)
            if wall < args.min_wall or not solid.contains(shapely.Point(cx, cy)):
                raise SystemExit(f"{name} ({cx},{cy}): wall {wall:.2f} < {args.min_wall} or outside")
            print(f"  {name} pocket ({cx:6.1f},{cy:5.1f}) wall {wall:.2f} mm")
            voids.append(void_cylinder(cx, cy))
        out = trimesh.util.concatenate([m] + voids)
        path = f"{HERE}/out/cat_{name}{stag}_magnet_{tag}.stl"
        out.export(path)
        print(f"{name}: size {np.round(m.extents, 1)} mm -> {path}")
    print(f"pocket D{POCKET_D}, z {z_floor:.2f}..{z_top:.2f} (magnet top {z_floor + MAG_H:.2f})")
    print(f"PAUSE before layer #{pause_layer} (slider {z_top + LAYER:.2f})")


if __name__ == "__main__":
    main()
