"""Рендер превью колпачка в out/preview*.png.

three.js в headless Chromium (Playwright для Node.js). three.js берётся с CDN; если CDN недоступен --
задайте THREE_DIR=<папка распакованного npm-пакета three@0.160.0>.
"""

import base64
import json
import os
import pathlib
import subprocess
import tempfile

import cadquery as cq

import cap as c

CDN = "https://cdn.jsdelivr.net/npm/three@0.160.0/"

HTML = r"""<!doctype html><html><body style="margin:0;background:#fff">
<script type="importmap">{"imports":{"three":"%CDN%build/three.module.js","three/addons/":"%CDN%examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import {STLLoader} from 'three/addons/loaders/STLLoader.js';
import {toCreasedNormals} from 'three/addons/utils/BufferGeometryUtils.js';
const P = window.SCENE;
const r = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
r.setPixelRatio(P.dpr); r.setSize(P.w, P.h); r.setClearColor(0xffffff); document.body.appendChild(r.domElement);
const s = new THREE.Scene();
s.add(new THREE.HemisphereLight(0xffffff, 0x8890a0, 1.5));
const d = new THREE.DirectionalLight(0xffffff, 1.7); d.position.set(-0.6, -1, 1.5); s.add(d);
const d2 = new THREE.DirectionalLight(0xffffff, 0.5); d2.position.set(1, 0.6, -0.4); s.add(d2);
const L = new STLLoader(); const box = new THREE.Box3();
for (const it of P.items) {
  const g = toCreasedNormals(L.parse(Uint8Array.from(atob(it.stl), c => c.charCodeAt(0)).buffer), Math.PI / 5);
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({color: it.color, roughness: .65, metalness: .05,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1}));
  m.position.set(...it.loc); s.add(m); box.expandByObject(m);
  const ed = new THREE.LineSegments(new THREE.EdgesGeometry(g, 40),
      new THREE.LineBasicMaterial({color: 0x1d1f23, transparent: true, opacity: .35}));
  ed.position.copy(m.position); s.add(ed);
}
const c = box.getCenter(new THREE.Vector3()), sz = box.getSize(new THREE.Vector3()).length();
const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, -5000, 5000);
cam.up.set(0, 0, 1);
cam.position.copy(c.clone().add(new THREE.Vector3(...P.dir).normalize().multiplyScalar(1500)));
cam.lookAt(c);
const k = sz * P.zoom, a = P.w / P.h;
cam.left = -k * a; cam.right = k * a; cam.top = k; cam.bottom = -k; cam.updateProjectionMatrix();
r.render(s, cam); window.DONE = true;
</script></body></html>""".replace("%CDN%", CDN)


def stl_b64(shape, tmp) -> str:
    p = pathlib.Path(tmp) / "x.stl"
    cq.exporters.export(shape, str(p), tolerance=0.005, angularTolerance=0.05)
    return base64.b64encode(p.read_bytes()).decode()


def half(shape):
    """Разрез по плоскости XZ: оставляем половину y > 0."""
    return shape.intersect(cq.Workplane("XY").box(40, 20, 60).translate((0, 10, 0)))


def scene(tmp):
    one = c.cap(c.MAIN_FIT)
    flipped = one.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, c.H))
    items = [(one, (-10, 0, 0), "#e0902a"), (half(one), (0, 0, 0), "#e0902a"),
             (flipped, (10, 0, 0), "#e0902a")]
    return [{"stl": stl_b64(s, tmp), "loc": list(loc), "color": col} for s, loc, col in items]


NODE_JS = r"""
const {chromium} = require('playwright');
const fs = require('fs');
const [htmlPath, pngPath, w, h, cdn, threeDir] = process.argv.slice(1);
(async () => {
  const b = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  const pg = await b.newPage({viewport: {width: +w, height: +h}});
  if (threeDir) await pg.route(cdn + '**', r => r.fulfill({
      path: threeDir + '/' + r.request().url().slice(cdn.length), contentType: 'text/javascript'}));
  await pg.setContent(fs.readFileSync(htmlPath, 'utf8'));
  await pg.waitForFunction('window.DONE === true', null, {timeout: 180000});
  await pg.screenshot({path: pngPath});
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
"""


def render(items, direction, path, tmp, zoom=0.4, w=1200, h=800):
    scene_js = json.dumps({"items": items, "dir": direction, "w": w, "h": h, "dpr": 2, "zoom": zoom})
    html = HTML.replace("<body", f"<script>window.SCENE = {scene_js};</script><body", 1)
    hp = pathlib.Path(tmp) / "scene.html"
    hp.write_text(html, encoding="utf-8")
    subprocess.run(["node", "-e", NODE_JS, str(hp), str(path), str(w), str(h), CDN,
                    os.environ.get("THREE_DIR", "")], check=True)
    print("saved", path)


if __name__ == "__main__":
    c.OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        render(scene(tmp), [-0.3, -1, 0.55], c.OUT / "preview.png", tmp, zoom=0.5, w=1200, h=700)
