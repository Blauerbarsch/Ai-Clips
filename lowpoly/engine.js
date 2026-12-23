// Low-Poly-Story-Engine: baut einfache 3D-Szenen aus einem JSON-Plan und rendert Frame für Frame.
// Bewusst simpel: Figuren aus Grundformen, fertige Bewegungen, wenige Sets. Deterministisch (kein Zufall ohne Seed).
import * as THREE from "./node_modules/three/build/three.module.js";

let W = 720, H = 1280;
let renderer, scene, camera, spec, curScene = -1, built = null;

// ------------------------------------------------------------ Hilfen
function rng(seed) {
  let s = seed >>> 0 || 1;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}
const ease = (x) => x * x * (3 - 2 * x);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
function mat(color, opts = {}) {
  return new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.85, metalness: 0.05, ...opts });
}
function mesh(geo, color, opts) {
  const m = new THREE.Mesh(geo, mat(color, opts));
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function box(w, h, d, color, x = 0, y = 0, z = 0, opts) {
  const m = mesh(new THREE.BoxGeometry(w, h, d), color, opts); m.position.set(x, y, z); return m;
}
function cyl(rt, rb, h, color, seg = 7, opts) { return mesh(new THREE.CylinderGeometry(rt, rb, h, seg), color, opts); }

// ------------------------------------------------------------ Figuren
// Cartoon-Look: Toon-Shading + schwarzer Umriss, große Köpfe, große Augen, Augenbrauen + Mund je nach Gefühl.
const GRAD = (() => { const d = new Uint8Array([90, 170, 255]); const t = new THREE.DataTexture(d, 3, 1, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();
const OUTLINE = new THREE.MeshBasicMaterial({ color: "#111", side: THREE.BackSide });
function toon(geo, color, outline = 0.06) {
  const m = new THREE.Mesh(geo, new THREE.MeshToonMaterial({ color, gradientMap: GRAD }));
  m.castShadow = true;
  if (outline) { const o = new THREE.Mesh(geo, OUTLINE); o.scale.setScalar(1 + outline); m.add(o); }
  return m;
}
const INK = new THREE.MeshBasicMaterial({ color: "#111" });
const WHITE = new THREE.MeshBasicMaterial({ color: "#fff" });

function bubbleTexture(text, color) {
  const c = document.createElement("canvas"); c.width = 256; c.height = 160;
  const g = c.getContext("2d");
  g.fillStyle = "#fff"; g.strokeStyle = "#111"; g.lineWidth = 10;
  g.beginPath(); g.roundRect(10, 10, 236, 110, 40); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(110, 118); g.lineTo(128, 152); g.lineTo(146, 118); g.fill(); g.stroke();
  g.fillStyle = "#fff"; g.fillRect(104, 108, 48, 12);
  g.fillStyle = color; g.font = "900 72px Inter, Arial, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
  g.fillText(text, 128, 68);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const REACT = { "!": ["!", "#ff3b3b"], "?": ["?", "#3b7bff"], haha: ["HA HA", "#ff9b00"], angry: ["#@!", "#e02020"],
  love: ["♥", "#ff3b8a"], sweat: ["...", "#555"], wow: ["WOW", "#9b30ff"], yes: ["YES!", "#18a050"] };
const ACTION_REACT = { shock: "!", shrug: "?", laugh: "haha", angry: "angry", cheer: "yes", jump: "yes", sad: "sweat" };

function makeFigure(a) {
  const g = new THREE.Group();
  const alien = a.kind === "alien";
  const skin = a.skin || (alien ? "#9fd0ff" : "#f5c9a0");
  const rig = new THREE.Group(); g.add(rig);              // rig = für Squash & Stretch
  const body = toon(new THREE.CapsuleGeometry(0.34, 0.32, 3, 8), a.color);
  body.position.y = 0.72; rig.add(body);
  const headPivot = new THREE.Group(); headPivot.position.y = alien ? 1.35 : 1.18; rig.add(headPivot);
  if (alien) { const neck = toon(new THREE.CylinderGeometry(0.08, 0.1, 0.35, 6), skin); neck.position.y = -0.05; headPivot.add(neck); }
  const head = toon(new THREE.IcosahedronGeometry(0.52, 2), skin);
  head.position.y = 0.42; if (alien) head.scale.set(0.95, 1.15, 0.95);
  headPivot.add(head);
  // Augen: weiß + Pupille, Augenbrauen
  const eyes = [], pupils = [], brows = [];
  for (const sx of [-1, 1]) {
    const e = new THREE.Mesh(new THREE.SphereGeometry(alien ? 0.17 : 0.14, 12, 10), WHITE);
    e.scale.z = 0.5; e.position.set(sx * 0.19, 0.48, 0.45); headPivot.add(e); eyes.push(e);
    const p = new THREE.Mesh(new THREE.SphereGeometry(0.075, 10, 8), INK);
    p.position.set(0, 0, 0.11); e.add(p); pupils.push(p);
    const br = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.045, 0.04), INK);
    br.position.set(sx * 0.19, 0.68, 0.46); headPivot.add(br); brows.push(br);
  }
  // Mund: Lächeln (Bogen), offener Mund (Ellipse)
  const smile = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.025, 6, 12, Math.PI), INK);
  smile.position.set(0, 0.27, 0.48); smile.rotation.z = Math.PI; headPivot.add(smile);
  const open = new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 8), new THREE.MeshBasicMaterial({ color: "#5a1010" }));
  open.scale.z = 0.3; open.position.set(0, 0.25, 0.47); headPivot.add(open);
  const cheekMat = new THREE.MeshBasicMaterial({ color: "#ff8a8a", transparent: true, opacity: 0.55 });
  for (const sx of [-1, 1]) { const ch = new THREE.Mesh(new THREE.CircleGeometry(0.06, 10), cheekMat); ch.position.set(sx * 0.33, 0.33, 0.44); ch.rotation.y = sx * 0.5; if (!alien) headPivot.add(ch); }
  // Haare / Hüte
  if (a.hat === "hair" || a.hat === "longhair") {
    const h = toon(new THREE.IcosahedronGeometry(0.55, 1), a.accent || "#4a2a12"); h.scale.set(1.03, 0.62, 1.02); h.position.set(0, 0.66, -0.04); headPivot.add(h);
    if (a.hat === "longhair") { const back = toon(new THREE.BoxGeometry(0.95, 0.75, 0.35), a.accent || "#4a2a12"); back.position.set(0, 0.25, -0.3); headPivot.add(back); }
  }
  if (a.hat === "cap") { const h = toon(new THREE.CylinderGeometry(0.46, 0.53, 0.25, 10), a.accent || "#333"); h.position.y = 0.82; headPivot.add(h); const brim = toon(new THREE.BoxGeometry(0.5, 0.05, 0.38), a.accent || "#333", 0.03); brim.position.set(0, 0.72, 0.45); headPivot.add(brim); }
  if (a.hat === "helmet") { const h = new THREE.Mesh(new THREE.IcosahedronGeometry(0.62, 2), new THREE.MeshToonMaterial({ color: "#cfefff", transparent: true, opacity: 0.3, gradientMap: GRAD })); h.position.y = 0.42; headPivot.add(h); }
  if (alien) { const ant = toon(new THREE.CylinderGeometry(0.02, 0.02, 0.35, 4), skin, 0.2); ant.position.set(0, 1.0, 0); headPivot.add(ant); const tip = toon(new THREE.SphereGeometry(0.07, 8, 6), a.accent || "#ffe14d"); tip.position.y = 1.2; headPivot.add(tip); }
  // Arme + Beine (kurz und rund)
  const limbs = {};
  for (const [name, x, y, len, r] of [["armL", -0.4, 0.92, 0.42, 0.09], ["armR", 0.4, 0.92, 0.42, 0.09], ["legL", -0.16, 0.32, 0.3, 0.1], ["legR", 0.16, 0.32, 0.3, 0.1]]) {
    const p = new THREE.Group(); p.position.set(x, y, 0);
    const isArm = name.startsWith("arm");
    const l = toon(new THREE.CapsuleGeometry(r, len - 2 * r, 2, 6), isArm ? a.color : (a.pants || "#2d3142"), 0.08);
    l.position.y = -len / 2; p.add(l);
    const end = toon(isArm ? new THREE.SphereGeometry(r * 1.35, 8, 6) : new THREE.BoxGeometry(0.2, 0.1, 0.3), isArm ? skin : "#222", 0.08);
    end.position.set(0, -len, isArm ? 0 : 0.06); p.add(end);
    rig.add(p); limbs[name] = p;
  }
  // Reaktions-Sprechblase
  const rk = a.react || ACTION_REACT[a.action];
  let bubble = null;
  if (rk && REACT[rk]) {
    bubble = new THREE.Sprite(new THREE.SpriteMaterial({ map: bubbleTexture(...REACT[rk]), depthTest: false }));
    bubble.scale.set(0.9, 0.56, 1); bubble.position.set(0, alien ? 2.75 : 2.45, 0); bubble.renderOrder = 10; g.add(bubble);
  }
  g.scale.setScalar((a.scale || 1) * (alien ? 1.1 : 1));
  g.userData = { rig, body, headPivot, eyes, pupils, brows, smile, open, limbs, bubble, baseScale: g.scale.x };
  return g;
}

const MOOD = { laugh: "happy", cheer: "happy", jump: "happy", wave: "happy", shock: "surprised", angry: "angry",
  sad: "sad", shrug: "unsure", talk: "neutral", stare: "neutral", sneak: "sly", point: "neutral", type: "neutral" };

// Fertige Bewegungen – bewusst übertrieben und federnd. t = Zeit in Szene (s), talk = Mundöffnung 0..1
function animate(fig, action, t, talk, a, dur) {
  const u = fig.userData, L = u.limbs;
  let bob = 0, sq = 1, lean = 0, aL = 0.15, aR = 0.15, aLz = 0.35, aRz = -0.35, lL = 0, lR = 0, hx = 0, hz = 0, hy = 0;
  const w = (f, ph = 0) => Math.sin(t * f + ph);
  switch (action) {
    case "talk":
      aR = -0.6 - Math.max(0, w(3.2)) * 0.9; aRz = -0.5; aL = -0.2 - Math.max(0, w(2.4, 1)) * 0.5; aLz = 0.6;
      hx = w(5) * 0.08 + talk * 0.08; hz = w(1.9) * 0.08; sq = 1 + talk * 0.05; break;
    case "walk": case "run": case "sneak": {
      const f = action === "run" ? 13 : action === "sneak" ? 5 : 9, amp = action === "run" ? 1.0 : 0.7;
      lL = w(f) * amp; lR = -lL; aL = -lL * 0.9; aR = lL * 0.9; aLz = 0.25; aRz = -0.25;
      bob = Math.abs(w(f)) * (action === "sneak" ? 0.02 : 0.1); sq = 1 + Math.abs(w(f)) * 0.06;
      if (action === "sneak") { lean = 0.3; aL = 0.9; aR = 0.9; }
      break;
    }
    case "laugh": {
      const k = Math.abs(w(16));
      bob = k * 0.1; sq = 1 - k * 0.1; hx = -0.4; aL = -0.3; aR = -0.3; aLz = 0.9; aRz = -0.9; lean = -0.15 + w(3) * 0.08; break;
    }
    case "shrug": {
      const k = Math.max(0, w(3));
      aL = -0.3; aR = -0.3; aLz = 0.9 + k * 0.7; aRz = -0.9 - k * 0.7; hz = k * 0.25; bob = k * 0.05; sq = 1 + k * 0.05; break;
    }
    case "point": aR = -1.6; aRz = -0.15; hx = 0.05; lean = 0.08 + w(4) * 0.03; break;
    case "wave": aR = -0.4; aRz = -2.4 + w(10) * 0.4; aL = 0.1; bob = Math.abs(w(5)) * 0.04; break;
    case "cheer": case "jump": {
      const ph = (t * 2.2) % 1, air = Math.sin(Math.PI * Math.min(1, ph / 0.7));
      bob = air * 0.55; sq = ph > 0.7 ? 0.78 + (ph - 0.7) / 0.3 * 0.22 : 1 + air * 0.12;
      aL = -0.2; aR = -0.2; aLz = 2.6 + air * 0.3; aRz = -2.6 - air * 0.3; lL = -air * 0.5; lR = -air * 0.5; break;
    }
    case "shock": {
      const k = Math.min(1, t / 0.25);
      lean = -0.22 * k; aL = -0.2; aR = -0.2; aLz = 2.5 * k; aRz = -2.5 * k; hx = -0.25 * k; bob = w(40) * 0.012; sq = 1 + 0.15 * (1 - k); break;
    }
    case "angry":
      aL = -0.4; aR = -0.4; aLz = 1.0; aRz = -1.0; lean = 0.15; bob = Math.abs(w(12)) * 0.05; sq = 1 + Math.abs(w(12)) * 0.05; hx = 0.15;
      lL = Math.max(0, w(12)) * 0.4; break;
    case "sad": hx = 0.22; aLz = 0.12; aRz = -0.12; lean = 0.12; sq = 0.95; break;
    case "type": aL = -1.2 + w(22) * 0.15; aR = -1.2 - w(22) * 0.15; aLz = 0.2; aRz = -0.2; hx = 0.2; break;
    case "stare": hy = w(0.7) * 0.25; break;
    default: aLz = 0.35 + w(1.6) * 0.06; aRz = -aLz; hy = w(0.8) * 0.2; sq = 1 + w(2.2) * 0.02;
  }
  // Szenen-Auftritt: kurzer "Pop"
  const pop = t < 0.3 ? 1 + Math.sin(Math.min(1, t / 0.3) * Math.PI) * 0.18 - (1 - t / 0.3) * 0.4 : 1;
  L.armL.rotation.set(aL, 0, -aLz); L.armR.rotation.set(aR, 0, -aRz);
  L.legL.rotation.x = lL; L.legR.rotation.x = lR;
  u.headPivot.rotation.set(hx, hy, hz);
  u.rig.scale.set(1 / Math.sqrt(sq), sq, 1 / Math.sqrt(sq));
  fig.scale.setScalar(u.baseScale * pop);
  fig.rotation.x = lean;
  fig.position.y = (a.y || 0) + bob;
  const p0 = a.from ?? a.x ?? 0, p1 = a.x ?? 0;
  const k = a.from !== undefined ? ease(clamp(t / Math.max(0.5, dur * 0.7), 0, 1)) : 1;
  fig.position.x = p0 + (p1 - p0) * k;
  if (NARROW[built.sc.set]) fig.position.x = clamp(fig.position.x, -NARROW[built.sc.set], NARROW[built.sc.set]);
  fig.position.z = a.z ?? 0;
  const walking = a.from !== undefined && k < 1;
  const facing = walking ? (p1 > p0 ? 0.9 : -0.9) : clamp(a.face ?? 0, -0.6, 0.6);
  fig.rotation.y = facing;
  // Gesicht
  const mood = MOOD[action] || "neutral";
  const blink = ((t * 10 + (a.seed || 0)) % 40) < 1.2 ? 0.1 : 1;
  const eyeS = mood === "surprised" ? 1.35 : mood === "angry" || mood === "sly" ? 0.8 : 1;
  for (const e of u.eyes) e.scale.set(eyeS, eyeS * blink * (mood === "happy" && action === "laugh" ? 0.35 : 1), 0.5);
  for (const p of u.pupils) p.position.set(Math.sin(t * 0.9 + (a.seed || 0)) * 0.03, mood === "sad" ? -0.04 : 0, 0.11);
  const browUp = mood === "surprised" ? 0.12 : mood === "unsure" ? 0.07 : mood === "sad" ? 0.02 : 0;
  u.brows.forEach((br, i) => {
    const sx = i === 0 ? -1 : 1;
    br.position.y = 0.68 + browUp;
    br.rotation.z = mood === "angry" ? sx * 0.45 : mood === "sad" ? -sx * 0.35 : mood === "unsure" ? (i ? 0.3 : 0) : 0;
  });
  const mouthOpen = action === "laugh" ? 0.8 + Math.abs(w(16)) * 0.4 : mood === "surprised" ? 1 : talk;
  u.open.visible = mouthOpen > 0.08;
  u.open.scale.set(mood === "surprised" ? 0.8 : 1.2, Math.max(0.15, mouthOpen) * 1.1, 0.3);
  u.smile.visible = !u.open.visible || mood === "happy";
  u.smile.rotation.z = mood === "sad" || mood === "angry" ? 0 : Math.PI;
  u.smile.position.y = mood === "sad" || mood === "angry" ? 0.2 : 0.27;
  if (u.bubble) {
    const bt = clamp((t - 0.15) / 0.25, 0, 1);
    const s = bt < 1 ? Math.sin(bt * Math.PI * 0.75) * 1.25 : 1 + Math.sin(t * 4) * 0.04;
    u.bubble.scale.set(0.9 * s, 0.56 * s, 1);
    u.bubble.material.opacity = bt > 0 ? 1 : 0;
  }
}

// ------------------------------------------------------------ Schiffe & Requisiten
function makeShip(style, color) {
  const g = new THREE.Group();
  if (style === "sleek") {
    const hull = mesh(new THREE.ConeGeometry(0.9, 4.2, 6), color || "#e9eef5"); hull.rotation.z = -Math.PI / 2; g.add(hull);
    for (const s of [-1, 1]) { const w = box(1.6, 0.08, 0.9, color || "#cfd8e3", -0.6, 0, s * 0.9); w.rotation.y = s * 0.3; g.add(w); }
    const cockpit = mesh(new THREE.IcosahedronGeometry(0.45, 0), "#5ad1ff", { emissive: "#1a6d99" }); cockpit.position.set(0.7, 0.35, 0); g.add(cockpit);
  } else {
    g.add(box(2.2, 1.1, 1.3, color || "#8a6a4a"));
    g.add(box(0.8, 0.7, 1.0, "#6b5038", 1.4, 0.1, 0));
    const win = box(0.05, 0.35, 0.7, "#ffd27a", 1.81, 0.2, 0, { emissive: "#aa7700" }); g.add(win);
    for (const z of [-0.5, 0.5]) { const e = cyl(0.25, 0.3, 0.5, "#555", 6); e.rotation.z = Math.PI / 2; e.position.set(-1.3, -0.2, z); g.add(e); }
    const patch = box(0.5, 0.5, 0.02, "#c0c4c8", -0.3, 0.1, 0.66); patch.rotation.z = 0.3; g.add(patch);
  }
  const flame = mesh(new THREE.ConeGeometry(0.25, 0.9, 6), "#ff9b30", { emissive: "#ff6a00" });
  flame.rotation.z = Math.PI / 2; flame.position.x = style === "sleek" ? -2.4 : -1.8; g.add(flame);
  g.userData.flame = flame;
  return g;
}

// ------------------------------------------------------------ Sets
const SETS = {
  council(root, c, r) {
    const floor = cyl(7, 7, 0.4, "#3b3f5c", 12); floor.position.y = -0.2; root.add(floor);
    const stage = cyl(1.3, 1.4, 0.3, c.accent, 10); stage.position.y = 0.15; root.add(stage);
    for (let tier = 0; tier < 3; tier++) {
      const ring = cyl(4 + tier * 1.2, 4 + tier * 1.2, 0.5, "#2a2e48", 16); ring.position.y = 0.25 + tier * 0.5; ring.scale.z = 0.6; ring.position.z = -2 - tier; root.add(ring);
      for (let i = 0; i < 9; i++) {
        const ang = Math.PI * (0.15 + 0.7 * i / 8);
        const f = makeFigure({ kind: "alien", color: ["#5aa0ff", "#9b6bff", "#4fd1a5", "#ff7aa8"][(i + tier) % 4], skin: "#a8d8ff", scale: 0.55 });
        f.position.set(Math.cos(ang) * (4 + tier * 1.2) * -1, 0.5 + tier * 0.5, -2 - tier - Math.sin(ang) * 1.8);
        f.userData.crowd = { seed: i * 7 + tier };
        root.add(f); built.crowd.push(f);
      }
    }
    built.bg = "#140f2a"; built.fog = ["#140f2a", 8, 30];
  },
  corridor(root, c, r) {
    root.add(box(5, 0.2, 30, "#5b6270", 0, -0.1, -10));
    for (const s of [-1, 1]) {
      root.add(box(0.3, 5, 30, "#3d4452", s * 2.5, 2.4, -10));
      for (let i = 0; i < 6; i++) { const p = cyl(0.12, 0.12, 30, ["#8a8f99", "#a0603a", "#6a7a8a"][i % 3], 6); p.rotation.x = Math.PI / 2; p.position.set(s * 2.2, 0.8 + i * 0.6, -10); root.add(p); }
      for (let i = 0; i < 8; i++) { const l = box(0.1, 0.25, 0.25, c.accent, s * 2.32, 3.5, -i * 4 + 2, { emissive: c.accent }); root.add(l); built.blink.push(l); }
    }
    root.add(box(5, 0.3, 30, "#2e3440", 0, 4.9, -10));
    built.bg = "#0b0f18"; built.fog = ["#0b0f18", 6, 26];
  },
  space(root, c, r) {
    const pos = [];
    for (let i = 0; i < 900; i++) { const th = r() * Math.PI * 2, ph = Math.acos(2 * r() - 1), R = 60; pos.push(R * Math.sin(ph) * Math.cos(th), R * Math.sin(ph) * Math.sin(th), R * Math.cos(ph)); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    root.add(new THREE.Points(geo, new THREE.PointsMaterial({ color: "#ffffff", size: 0.18 })));
    const planet = mesh(new THREE.IcosahedronGeometry(9, 2), "#3a4fd0"); planet.position.set(-14, -12, -30); root.add(planet);
    built.bg = "#05060f"; built.fog = null;
  },
  hangar(root, c, r) {
    root.add(box(16, 0.2, 16, "#4a4f5a", 0, -0.1, -3));
    for (let i = -7; i <= 7; i += 2) root.add(box(0.04, 0.01, 16, "#e8c547", i, 0.01, -3));
    root.add(box(16, 16, 0.3, "#3a4250", 0, 8, -11));
    for (let i = 0; i < 4; i++) root.add(box(1, 1, 1, "#9a7a4a", -6 + (i % 2) * 1.1, 0.5 + Math.floor(i / 2), -9));
    const door = box(8, 5, 0.1, c.accent, 0, 2.5, -10.8, { emissive: c.accent, emissiveIntensity: 0.25 }); root.add(door);
    built.bg = "#2a3240"; built.fog = ["#2a3240", 12, 34];
  },
  garage(root, c, r) {
    root.add(box(14, 0.2, 14, "#6b6b6b", 0, -0.1, -3));
    root.add(box(14, 6, 0.3, "#8a7a68", 0, 3, -8));
    root.add(box(4, 1, 1.2, "#7a4a2a", -4, 0.5, -6.5)); // Werkbank
    for (let i = 0; i < 5; i++) root.add(box(0.15, 0.6, 0.1, "#999", -5.5 + i * 0.6, 2.5, -7.8));
    built.bg = "#2a221c"; built.fog = ["#2a221c", 10, 30];
  },
  room(root, c, r) {
    root.add(box(14, 0.2, 14, "#b08560", 0, -0.1, -3));
    root.add(box(14, 6, 0.3, "#e8dcc8", 0, 3, -6));
    const sofa = new THREE.Group(); sofa.add(box(3, 0.6, 1, "#6a4fb0", 0, 0.3, 0)); sofa.add(box(3, 0.8, 0.3, "#5a3fa0", 0, 0.8, -0.4)); sofa.position.set(-3, 0, -4.8); root.add(sofa);
    root.add(box(2, 1.4, 0.1, "#9ad6ff", 3, 3, -5.8, { emissive: "#335" }));
    const lamp = cyl(0.05, 0.05, 2, "#333"); lamp.position.set(4.5, 1, -4.5); root.add(lamp);
    const shade = cyl(0.25, 0.45, 0.5, "#ffe9a8", 8, { emissive: "#aa8" }); shade.position.set(4.5, 2.1, -4.5); root.add(shade);
    built.bg = "#3a2c22"; built.fog = ["#3a2c22", 12, 30];
  },
  office(root, c, r) {
    root.add(box(16, 0.2, 16, "#6f7a80", 0, -0.1, -3));
    root.add(box(16, 6, 0.3, "#d7dde0", 0, 3, -7));
    for (const x of [-4, 0, 4]) {
      root.add(box(2.2, 0.1, 1.1, "#c8b08a", x, 1.0, -4.5));
      root.add(box(0.1, 1, 0.1, "#555", x - 1, 0.5, -4.5)); root.add(box(0.1, 1, 0.1, "#555", x + 1, 0.5, -4.5));
      root.add(box(0.9, 0.6, 0.05, "#111", x, 1.45, -4.8)); root.add(box(0.8, 0.5, 0.02, c.accent, x, 1.45, -4.77, { emissive: c.accent, emissiveIntensity: 0.6 }));
    }
    const plant = mesh(new THREE.IcosahedronGeometry(0.6, 0), "#3a9a4a"); plant.position.set(6.5, 1.2, -5.5); root.add(plant);
    built.bg = "#9aa6ad"; built.fog = ["#9aa6ad", 12, 34];
  },
  street(root, c, r, night) {
    root.add(box(40, 0.2, 40, night ? "#1f2a1f" : "#5c8a4a", 0, -0.12, -6));
    root.add(box(40, 0.05, 4, "#3a3a3a", 0, 0, -1));
    for (let i = -3; i <= 3; i++) {
      const hx = i * 4.5, col = ["#d98c5f", "#8fb3d9", "#e0c873", "#b38fd9"][(i + 3) % 4];
      root.add(box(3.2, 2.6, 3, col, hx, 1.3, -7));
      const roof = mesh(new THREE.ConeGeometry(2.6, 1.6, 4), "#7a3a2a"); roof.rotation.y = Math.PI / 4; roof.position.set(hx, 3.4, -7); root.add(roof);
      root.add(box(0.7, 1.2, 0.05, "#4a2f1f", hx, 0.6, -5.48));
      root.add(box(0.6, 0.6, 0.05, night ? "#ffd27a" : "#9ad6ff", hx + 1, 1.6, -5.48, night ? { emissive: "#aa7700" } : {}));
      const tree = mesh(new THREE.IcosahedronGeometry(0.9, 0), "#2f7a3a"); tree.position.set(hx + 2.2, 1.8, -4.5); root.add(tree);
    }
    if (night) { const moon = mesh(new THREE.IcosahedronGeometry(1.5, 1), "#fff6d8", { emissive: "#bba" }); moon.position.set(6, 12, -25); root.add(moon); }
    built.bg = night ? "#0a0d1c" : "#8ec7ff"; built.fog = night ? ["#0a0d1c", 8, 35] : ["#8ec7ff", 18, 50];
  },
  airplane(root, c, r) {
    root.add(box(5, 0.2, 30, "#3d4a6a", 0, -0.1, -10));
    for (let i = 0; i < 8; i++) for (const x of [-1.6, -0.9, 0.9, 1.6]) {
      root.add(box(0.6, 0.5, 0.6, i < 2 ? "#a03a3a" : "#3a5aa0", x, 0.55, -i * 2.2 - 2)); root.add(box(0.6, 1, 0.15, i < 2 ? "#a03a3a" : "#3a5aa0", x, 1.1, -i * 2.2 - 1.75));
    }
    for (const s of [-1, 1]) root.add(box(0.2, 4, 30, "#e8e8ee", s * 2.5, 2, -10));
    built.bg = "#cfd6e0"; built.fog = ["#cfd6e0", 8, 28];
  },
  store(root, c, r) {
    root.add(box(16, 0.2, 16, "#d8d8d0", 0, -0.1, -3));
    for (const x of [-5, -2, 4]) { root.add(box(1.2, 2.4, 5, "#8a8a95", x, 1.2, -5)); for (let k = 0; k < 4; k++) root.add(box(1.25, 0.3, 4.6, ["#e05a5a", "#5ab0e0", "#e0c05a", "#6ad08a"][k], x, 0.4 + k * 0.6, -5)); }
    root.add(box(3, 1.1, 1, "#6a4a3a", 1, 0.55, -1.8));
    built.bg = "#e8ecf0"; built.fog = ["#e8ecf0", 12, 34];
  },
};

// ------------------------------------------------------------ Szenenaufbau
function buildScene(sc) {
  scene = new THREE.Scene();
  built = { actors: {}, crowd: [], blink: [], ships: {}, meteors: [], sc };
  const r = rng(sc.seed || 7);
  const root = new THREE.Group(); scene.add(root);
  const c = { accent: spec.accent || "#36d6ff" };
  const setName = SETS[sc.set] ? sc.set : (sc.set === "street_night" ? "street" : "room");
  SETS[setName](root, c, r, sc.set === "street_night" || sc.night);
  scene.background = new THREE.Color(built.bg);
  if (built.fog) scene.fog = new THREE.Fog(...built.fog);
  // Licht: warmes Haupt-Licht + Nischenfarbe als Kante
  scene.add(new THREE.HemisphereLight("#ffffff", "#6a6a8a", 2.0));
  const sun = new THREE.DirectionalLight("#fff3e0", 2.8); sun.position.set(4, 9, 6); sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024); Object.assign(sun.shadow.camera, { left: -10, right: 10, top: 10, bottom: -10 });
  scene.add(sun);
  const rim = new THREE.DirectionalLight(spec.accent || "#36d6ff", 2.5); rim.position.set(-5, 4, -6); scene.add(rim);
  for (const a of sc.actors || []) {
    const f = makeFigure(a); f.userData.spec = a; root.add(f); built.actors[a.id] = f;
  }
  for (const s of sc.ships || []) {
    const sh = makeShip(s.style, s.color); sh.userData.spec = s; root.add(sh); built.ships[s.id] = sh;
    if (s.scale) sh.scale.setScalar(s.scale);
  }
  if (sc.meteors) for (let i = 0; i < 40; i++) {
    const m = mesh(new THREE.IcosahedronGeometry(0.2 + r() * 0.5, 0), "#7a5a4a", { emissive: "#401000" });
    m.userData.v = [r() * 2 - 6, -r() * 2 - 1, r() * 2 - 1]; m.userData.p = [r() * 30 - 5, r() * 20 - 4, -r() * 10 - 2];
    root.add(m); built.meteors.push(m);
  }
  if (sc.tow) {
    const line = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1, 4), new THREE.MeshBasicMaterial({ color: spec.accent || "#36d6ff" }));
    root.add(line); built.tow = line;
  }
  camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 200);
}

function focusPoint(sc) {
  const ids = sc.focus ? [sc.focus] : Object.keys(built.actors);
  const v = new THREE.Vector3(); let n = 0;
  for (const id of ids) { const o = built.actors[id] || built.ships[id]; if (o) { v.add(o.position); n++; } }
  if (!n) for (const o of Object.values(built.ships)) { v.add(o.position); n++; }
  if (n) v.divideScalar(n);
  return v;
}

const NARROW = { corridor: 1.6, airplane: 1.4 };
function placeCamera(sc, t, dur) {
  const k = ease(clamp(t / dur, 0, 1));
  const f = focusPoint(sc);
  if (NARROW[sc.set]) f.x = clamp(f.x, -NARROW[sc.set], NARROW[sc.set]);
  const actors = Object.values(built.actors);
  const space = sc.set === "space" || !actors.length;
  const portrait = H > W;
  if (space) {
    let dist = 13;
    if (sc.camera === "push_in") dist = 14 - k * 2; else if (sc.camera === "pull_out") dist = 11 + k * 2.5; else if (sc.camera === "close") dist = 8;
    camera.position.set(f.x + 2, f.y + 2.5, f.z + dist); camera.lookAt(f.x, f.y, f.z); return;
  }
  // Figuren füllen das Bild: Abstand aus der Breite der Gruppe
  const xs = actors.map((o) => o.position.x);
  const spread = sc.focus ? 0 : Math.max(...xs) - Math.min(...xs);
  const crowd = sc.crowd ? 1.6 : 0;
  let dist = (portrait ? 6.6 : 4.2) + spread * (portrait ? 1.2 : 0.6) + crowd, lookY = portrait ? 0.75 : 1.0, h = 1.9, side = 0;
  switch (sc.camera) {
    case "close": dist = portrait ? 4.6 : 3.2; lookY = portrait ? 1.05 : 1.3; h = 1.9; break;
    case "push_in": dist -= k * 0.8; break;
    case "pull_out": dist += k * 0.8; break;
    case "orbit": side = -0.25 + k * 0.5; break;
    case "low": h = 0.5; lookY = 1.3; break;
    case "high": h = 4.5; dist += 1.5; lookY = 0.8; break;
  }
  const fz = sc.focus ? f.z : actors.reduce((s, o) => s + o.position.z, 0) / actors.length;
  camera.position.set(f.x + Math.sin(side) * dist, (sc.focus ? 0 : (actors[0].userData.spec.y || 0)) + h, fz + Math.cos(side) * dist);
  camera.lookAt(f.x, (actors[0].userData.spec.y || 0) + lookY, fz);
}

function update(sc, t, talkVal) {
  const dur = sc.end - sc.start;
  for (const [id, f] of Object.entries(built.actors)) {
    const a = f.userData.spec;
    const talk = (a.talk ? talkVal : 0);
    animate(f, a.action || "idle", t, talk, a, dur);
  }
  for (const f of built.crowd) {
    const s = f.userData.crowd.seed;
    const act = sc.crowd || "idle";
    const ud = f.userData, L = ud.limbs;
    const k = act === "laugh" ? Math.abs(Math.sin(t * 13 + s)) : act === "cheer" ? Math.abs(Math.sin(t * 5 + s)) : 0;
    f.position.y = f.position.y * 0.0 + (f.userData.baseY ??= f.position.y) + k * 0.12;
    ud.headPivot.rotation.x = act === "laugh" ? -0.3 : act === "vote" ? 0 : Math.sin(t + s) * 0.1;
    const up = act === "cheer" || act === "vote" ? -2.8 : act === "laugh" ? -0.5 : 0;
    L.armR.rotation.x = up; L.armL.rotation.x = act === "cheer" ? -2.8 : act === "laugh" ? -0.5 : 0;
    ud.open.visible = act === "laugh" || act === "cheer"; ud.open.scale.set(1.2, act === "laugh" ? 1 + Math.abs(Math.sin(t * 13 + s)) * 0.5 : 0.9, 0.3); ud.smile.visible = !ud.open.visible;
    if (ud.bubble) ud.bubble.visible = false;
    f.lookAt(0, f.position.y, 3);
  }
  for (const [i, l] of built.blink.entries()) l.material.emissiveIntensity = ((Math.floor(t * 2 + i) % 3) === 0) ? 0.1 : 1.2;
  for (const [id, sh] of Object.entries(built.ships)) {
    const s = sh.userData.spec;
    const p0 = s.from || [s.x ?? 0, s.y ?? 0, s.z ?? 0], p1 = [s.x ?? 0, s.y ?? 0, s.z ?? 0];
    const k = s.from ? clamp(t / dur, 0, 1) : 0;
    sh.position.set(p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k + Math.sin(t * 1.3 + id.length) * 0.15, p0[2] + (p1[2] - p0[2]) * k);
    sh.rotation.set(Math.sin(t * 0.9) * 0.05, s.facing ?? 0, Math.sin(t * 1.1) * 0.08 + (s.action === "dark" ? Math.sin(t * 0.5) * 0.2 : 0));
    sh.userData.flame.visible = s.action !== "dark";
    sh.userData.flame.scale.y = 0.8 + Math.sin(t * 25) * 0.25;
  }
  if (built.tow) {
    const a = built.ships[sc.tow[0]], b = built.ships[sc.tow[1]];
    if (a && b) {
      const pa = a.position.clone().add(new THREE.Vector3(-1.6 * a.scale.x, 0, 0)), pb = b.position.clone().add(new THREE.Vector3(2 * b.scale.x, 0, 0));
      built.tow.position.copy(pa).add(pb).multiplyScalar(0.5);
      built.tow.scale.y = pa.distanceTo(pb);
      built.tow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), pb.clone().sub(pa).normalize());
    }
  }
  for (const m of built.meteors) {
    const [vx, vy, vz] = m.userData.v, [px, py, pz] = m.userData.p;
    const T = (t * 3) % 12;
    m.position.set(((px + vx * T) % 30 + 30) % 30 - 15, ((py + vy * T) % 20 + 20) % 20 - 8, pz);
    m.rotation.set(t * vx, t * vy, 0);
  }
  placeCamera(sc, t, dur);
}

// ------------------------------------------------------------ API für den Renderer
window.setup = (s) => {
  spec = s; W = s.width; H = s.height;
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H); renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  document.body.appendChild(renderer.domElement);
  return true;
};

window.renderAt = (t) => {
  const idx = Math.max(0, spec.scenes.findIndex((s) => t >= s.start && t < s.end));
  const i = idx === -1 ? spec.scenes.length - 1 : idx;
  if (i !== curScene) { curScene = i; buildScene(spec.scenes[i]); }
  const sc = spec.scenes[i];
  const env = spec.env || [];
  const talkVal = env[Math.min(env.length - 1, Math.floor(t * (spec.envFps || 30)))] || 0;
  update(sc, t - sc.start, clamp(talkVal, 0, 1));
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL("image/jpeg", 0.9);
};
