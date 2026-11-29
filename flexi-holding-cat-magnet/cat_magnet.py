"""Flexi Holding Cat (short + long): closed chest pocket for a D9.9 x 2.5 mm
magnet that is dropped in during a print pause.

The torso segments are nested shells (max inscribed circle ~D9.4), so the
only solid spot big enough is the chest/throat under the head, between the
front legs.  It is the same body in both cats, same coordinates.

The pocket lies fully inside solid material, so "body minus cylinder" is
simply the original mesh plus the cylinder's surface turned inside out
(a closed internal void).  This avoids touching the original mesh, whose
nose region is not manifold.

Usage: python3 cat_magnet.py [first_layer_mm]   (default 0.20)
"""
import sys
import numpy as np
import trimesh
import manifold3d as mf

HERE = __file__.rsplit("/", 1)[0] or "."
MODELS = {"short": "Flexi_Holding-Cat_v1.stl", "long": "Flexi_Holding-Cat_Long_v1.stl"}

LAYER = 0.28
FIRST = float(sys.argv[1]) if len(sys.argv) > 1 else 0.20
MAG_D, MAG_H = 9.9, 2.5
POCKET_D = 10.2                 # +0.3 mm for the FDM hole shrink
FLOOR_LAYERS = 2
CENTER_XY = (-26.5, 0.0)        # original model coords (x along the cat)
MIN_WALL = 2.0                  # required side/top wall

z_floor = FIRST + (FLOOR_LAYERS - 1) * LAYER
n_pocket = int(np.ceil((MAG_H + 0.1) / LAYER))
z_top = z_floor + n_pocket * LAYER
pause_layer = FLOOR_LAYERS + n_pocket + 1


def wall_clearance(mesh, cx, cy):
    """Min distance from the pocket cylinder to any non-bed surface."""
    P = np.vstack([mesh.vertices, mesh.triangles_center,
                   trimesh.sample.sample_surface(mesh, 1_500_000, seed=1)[0]])
    P = P[(np.abs(P[:, 0] - cx) < 15) & (P[:, 2] > 0.02)]
    d = P - [cx, cy, 0]
    r = np.hypot(d[:, 0], d[:, 1])
    out = np.sqrt(np.maximum(r - POCKET_D / 2, 0) ** 2 +
                  np.maximum(np.maximum(z_floor - P[:, 2], P[:, 2] - z_top), 0) ** 2)
    return out.min()


def main():
    cx, cy = CENTER_XY
    cyl = mf.Manifold.cylinder(z_top - z_floor, POCKET_D / 2, POCKET_D / 2, 128).translate((cx, cy, z_floor))
    cm = cyl.to_mesh()
    void = trimesh.Trimesh(cm.vert_properties[:, :3], cm.tri_verts)
    void.invert()                                   # inward normals -> cavity
    tag = f"L{LAYER:.2f}_first{FIRST:.2f}".replace(".", "")
    for name, fn in MODELS.items():
        m = trimesh.load(f"{HERE}/in/{fn}", process=False)
        m.apply_translation([0, 0, -m.bounds[0, 2]])  # model floats at z=0.5 -> put on bed
        wall = wall_clearance(m, cx, cy)
        if wall < MIN_WALL:
            raise SystemExit(f"{name}: wall {wall:.2f} < {MIN_WALL}")
        if not m.contains([[cx, cy, (z_floor + z_top) / 2]])[0]:
            raise SystemExit(f"{name}: pocket centre not inside solid")
        out = trimesh.util.concatenate([m, void])
        path = f"{HERE}/out/cat_{name}_magnet_{tag}.stl"
        out.export(path)
        print(f"{name}: wall {wall:.2f} mm -> {path}")
    print(f"pocket D{POCKET_D} at x={cx} y={cy}, z {z_floor:.2f}..{z_top:.2f} "
          f"(magnet top {z_floor + MAG_H:.2f})")
    print(f"PAUSE before layer #{pause_layer} (slider {z_top + LAYER:.2f})")


if __name__ == "__main__":
    main()
