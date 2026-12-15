/* Draw an SO-101 arm and its tabletop from real solo-skills data. Pure function of the frame it is given. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  function proj(p, view) {
    // World: x forward, y left, z up (meters). Orthographic camera, yaw then pitch.
    const c = Math.cos(view.yaw), s = Math.sin(view.yaw);
    const X = p[0] * c - p[1] * s, Y = p[0] * s + p[1] * c;
    const ce = Math.cos(view.pitch), se = Math.sin(view.pitch);
    return [view.cx + Y * view.scale * -1, view.cy - (p[2] * ce - X * se) * view.scale, X * ce + p[2] * se];
  }
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function frameAt(frames, t) {
    if (t <= frames[0].t) return frames[0];
    for (let i = 1; i < frames.length; i++) {
      if (frames[i].t >= t) {
        const A = frames[i - 1], B = frames[i];
        const k = (t - A.t) / Math.max(B.t - A.t, 1e-9);
        return { t, label: B.label, g: lerp(A.g, B.g, k), idx: i,
                 q: A.q.map((v, j) => lerp(v, B.q[j], k)),
                 p: A.p.map((pt, j) => pt.map((v, m) => lerp(v, B.p[j][m], k))) };
      }
    }
    const L = frames[frames.length - 1];
    return { ...L, idx: frames.length - 1 };
  }
  function box(g, center, size, view, fill, stroke) {
    const [cx, cy, cz] = center, h = size / 2;
    const corners = [];
    for (const dx of [-h, h]) for (const dy of [-h, h]) for (const dz of [-h, h]) corners.push([cx + dx, cy + dy, cz + dz]);
    const P = corners.map((c) => proj(c, view));
    const faces = [[1, 3, 7, 5], [4, 5, 7, 6], [2, 3, 7, 6], [0, 1, 3, 2], [0, 1, 5, 4], [0, 2, 6, 4]];
    const shade = [1.0, 0.78, 0.62, 0.5, 0.7, 0.55];
    faces.map((f, i) => ({ f, i, z: f.reduce((a, k) => a + P[k][2], 0) }))
      .sort((a, b) => a.z - b.z)
      .forEach(({ f, i }) => el("polygon", { points: f.map((k) => P[k][0] + "," + P[k][1]).join(" "), fill, "fill-opacity": shade[i], stroke, "stroke-width": 1.5 }, g));
  }
  function bowl(g, c, view, color) {
    const pts = [], rim = [];
    for (let i = 0; i <= 48; i++) {
      const a = (i / 48) * Math.PI * 2;
      pts.push(proj([c[0] + 0.045 * Math.cos(a), c[1] + 0.045 * Math.sin(a), c[2] + 0.004], view));
      rim.push(proj([c[0] + 0.06 * Math.cos(a), c[1] + 0.06 * Math.sin(a), c[2] + 0.04], view));
    }
    el("polygon", { points: rim.map((p) => p[0] + "," + p[1]).join(" "), fill: color, "fill-opacity": 0.18, stroke: color, "stroke-width": 3 }, g);
    el("polygon", { points: pts.map((p) => p[0] + "," + p[1]).join(" "), fill: color, "fill-opacity": 0.35 }, g);
  }
  const GEOM = { h0: 0.105, l1: 0.116, l2: 0.135, l3: 0.095 };
  function fk(q) {
    const pan = q[0], a1 = q[1], a2 = q[1] + q[2], a3 = q[1] + q[2] + q[3];
    const r = [0, 0, GEOM.l1 * Math.cos(a1)], h = [0, GEOM.h0, GEOM.h0 + GEOM.l1 * Math.sin(a1)];
    r.push(r[2] + GEOM.l2 * Math.cos(a2)); h.push(h[2] + GEOM.l2 * Math.sin(a2));
    r.push(r[3] + GEOM.l3 * Math.cos(a3)); h.push(h[3] + GEOM.l3 * Math.sin(a3));
    return r.map((rr, i) => [rr * Math.cos(pan), rr * Math.sin(pan), h[i]]);
  }
  window.SoloArm = {
    proj, frameAt, fk,
    drawPose(svg, q, grip, opts) {
      const one = { objects: {}, final: {}, steps: [], frames: [{ t: 0, q, g: grip, p: fk(q), label: "" }] };
      return this.draw(svg, one, 0, { ...opts, objects: opts.objects === undefined ? false : opts.objects });
    },
    draw(svg, data, t, opts) {
      const view = opts.view;
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      const g = el("g", {}, svg);
      // table grid
      for (let i = -4; i <= 4; i++) {
        const a = proj([0.05, i * 0.05, 0], view), b = proj([0.35, i * 0.05, 0], view);
        el("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "#ffffff", "stroke-opacity": 0.07, "stroke-width": 1.5 }, g);
      }
      for (let i = 1; i <= 7; i++) {
        const a = proj([i * 0.05, -0.2, 0], view), b = proj([i * 0.05, 0.2, 0], view);
        el("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "#ffffff", "stroke-opacity": 0.07, "stroke-width": 1.5 }, g);
      }
      const f = frameAt(data.frames, t);
      // which object is held at this frame
      let held = null, objs = JSON.parse(JSON.stringify(data.objects));
      const steps = data.steps;
      const gi = steps.find((s) => s.skill === "grasp"), ri = steps.find((s) => s.skill === "release");
      const closeIdx = gi ? gi.to : 1e9, openIdx = ri ? ri.to : 1e9;
      if (f.idx >= closeIdx && f.idx < openIdx) held = gi.object;
      if (f.idx >= openIdx) for (const k in data.final) objs[k] = data.final[k];
      const tip = f.p[4];
      if (held) objs[held] = [tip[0], tip[1], tip[2]];
      if (opts.objects !== false) {
        for (const k of Object.keys(objs)) if (k.indexOf("bowl") >= 0) bowl(g, objs[k], view, "#3D9CC4");
        for (const k of Object.keys(objs)) if (k.indexOf("bowl") < 0)
          box(g, objs[k], 0.025, view, k.indexOf("red") >= 0 ? "#F0506E" : "#4D86F0", "#0b1020");
      }
      // shadow of tip
      const sh = proj([tip[0], tip[1], 0], view);
      el("ellipse", { cx: sh[0], cy: sh[1], rx: 22, ry: 8, fill: "#000", "fill-opacity": 0.35 }, g);
      // base
      const b0 = proj([0, 0, 0], view);
      el("ellipse", { cx: b0[0], cy: b0[1], rx: 52, ry: 18, fill: opts.color2 || "#2a2f45" }, g);
      // links
      const P = f.p.map((p) => proj(p, view));
      const widths = [26, 22, 18, 12];
      const col = opts.color || "#836AE4";
      for (let i = 0; i < 4; i++) {
        el("line", { x1: P[i][0], y1: P[i][1], x2: P[i + 1][0], y2: P[i + 1][1], stroke: "#0b1020", "stroke-width": widths[i] + 6, "stroke-linecap": "round" }, g);
        el("line", { x1: P[i][0], y1: P[i][1], x2: P[i + 1][0], y2: P[i + 1][1], stroke: i % 2 ? (opts.colorB || "#AD94F9") : col, "stroke-width": widths[i], "stroke-linecap": "round" }, g);
      }
      for (let i = 1; i < 4; i++) el("circle", { cx: P[i][0], cy: P[i][1], r: 9, fill: "#0b1020", stroke: "#fff", "stroke-opacity": 0.8, "stroke-width": 3 }, g);
      // gripper jaws
      const gap = (f.g / 0.046) * 16 + 4;
      el("line", { x1: P[4][0] - gap, y1: P[4][1] - 18, x2: P[4][0] - gap, y2: P[4][1] + 8, stroke: "#fff", "stroke-width": 6, "stroke-linecap": "round" }, g);
      el("line", { x1: P[4][0] + gap, y1: P[4][1] - 18, x2: P[4][0] + gap, y2: P[4][1] + 8, stroke: "#fff", "stroke-width": 6, "stroke-linecap": "round" }, g);
      return f;
    },
  };
})();
