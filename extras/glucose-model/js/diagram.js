/* =============================================================================
 * diagram.js — Pathway map: hepatic "glucose ⇄ pyruvate", 10 steps + gluconeogenic bypasses
 * -----------------------------------------------------------------------------
 * Plain ES5; runs by double-clicking index.html; depends only on window.MODEL (optional).
 * Public API:
 *   DIAGRAM.render(svgEl, state)    full rebuild
 *   DIAGRAM.updateFlux(svgEl, sol)  redraw for a new solution (line width/direction follow)
 *   DIAGRAM.highlight(svgEl, kind, id)
 *   DIAGRAM.focus(svgEl, kind, id)
 *   DIAGRAM.fit(svgEl)
 *
 * Visual grammar (temp/spec/entities.md §6)
 *   Glycolysis      blue   #1f5f8b solid  (①–⑩)
 *   Gluconeogenesis orange #b4622a dashed (4 bypasses)
 *   Boundary        grey   #9a9a9a dotted (not expanded)
 *   Line width ∝ net flux (1.6–6 px); arrow direction = net flux direction
 *
 * Layout (viewBox 1000×720) — serpentine, three rows
 *   Blood      [Glucose]
 *   ┌ Hepatocyte ──────────────────────────────┐
 *   │ ER[G6Pase]                                │
 *   │ ①GK↓ G6P →②→ F6P →③→ F1,6BP              │  y=272
 *   │                         ④↓                │
 *   │ 1,3BPG ←⑥← G3P ←⑤← DHAP                   │  y=396
 *   │ ⑦↓                                        │
 *   │ 3-PG →⑧→ 2-PG →⑨→ PEP →⑩↓→ Pyruvate      │  y=520/632
 *   │  ┌ Mitochondrion ┐  OAA ←── PC ──┘        │
 *   └───────────────────────────────────────────┘
 * ========================================================================== */
(function (root) {
  'use strict';

  var NS = 'http://www.w3.org/2000/svg';

  var COLOR = {
    gly: '#1f5f8b',
    gng: '#b4622a',
    edge: '#9a9a9a',
    ink: '#1a1a1a',
    ink2: '#444444',
    ink3: '#6b6b6b',
    line: '#cfcfcf',
    blood: '#fdf6e3',
    cytosol: '#ffffff',
    mito: '#eef4f8',
    er: '#f4eefa',
    nodeFill: '#ffffff',
    nodeStroke: '#8fb0c4'
  };

  var VIEW = { w: 1000, h: 720 };

  /* ==========================================================================
   * 1. Compartments
   * ======================================================================== */
  var COMPARTMENTS = [
    { id: 'blood', x: 14, y: 52, w: 300, h: 78, fill: COLOR.blood,
      label: 'Blood / extracellular', sub: '' },
    { id: 'cell', x: 14, y: 150, w: 706, h: 552, fill: COLOR.cytosol,
      label: 'Hepatocyte · cytosol', sub: '' },
    { id: 'er', x: 26, y: 162, w: 132, h: 58, fill: COLOR.er,
      label: 'ER lumen', sub: '' },
    { id: 'mito', x: 150, y: 586, w: 320, h: 104, fill: COLOR.mito,
      label: 'Mitochondrion', sub: '' }
  ];

  /* ==========================================================================
   * 2. Metabolite nodes
   * ======================================================================== */
  var NODES = [
    { id: 'GLU', cx: 164, cy: 92, w: 150, h: 44, abbr: 'Glucose', zh: 'glucose',
      compartment: 'blood', tier: 1 },

    { id: 'G6P', cx: 164, cy: 272, w: 118, h: 42, abbr: 'G6P', zh: 'glucose 6-phosphate', compartment: 'cell', tier: 1 },
    { id: 'F6P', cx: 365, cy: 272, w: 118, h: 42, abbr: 'F6P', zh: 'fructose 6-phosphate', compartment: 'cell', tier: 1 },
    { id: 'F16BP', cx: 569, cy: 272, w: 132, h: 42, abbr: 'F1,6BP', zh: 'fructose 1,6-bisphosphate', compartment: 'cell', tier: 1 },

    { id: 'DHAP', cx: 569, cy: 396, w: 112, h: 40, abbr: 'DHAP', zh: 'dihydroxyacetone phosphate', compartment: 'cell', tier: 2 },
    { id: 'G3P', cx: 365, cy: 396, w: 112, h: 40, abbr: 'G3P', zh: 'glyceraldehyde 3-phosphate', compartment: 'cell', tier: 2 },
    { id: 'BPG13', cx: 158, cy: 396, w: 118, h: 42, abbr: '1,3BPG', zh: '1,3-bisphosphoglycerate', compartment: 'cell', tier: 1 },

    { id: 'PG3', cx: 158, cy: 520, w: 112, h: 40, abbr: '3PG', zh: '3-phosphoglycerate', compartment: 'cell', tier: 2 },
    { id: 'PG2', cx: 365, cy: 520, w: 112, h: 40, abbr: '2PG', zh: '2-phosphoglycerate', compartment: 'cell', tier: 2 },
    { id: 'PEP', cx: 569, cy: 520, w: 112, h: 40, abbr: 'PEP', zh: 'phosphoenolpyruvate', compartment: 'cell', tier: 1 },

    { id: 'PYR', cx: 569, cy: 632, w: 118, h: 42, abbr: 'Pyruvate', zh: 'pyruvate', compartment: 'cell', tier: 1 },
    { id: 'OAA', cx: 310, cy: 638, w: 118, h: 42, abbr: 'OAA', zh: 'oxaloacetate', compartment: 'mito', tier: 2 }
  ];

  function nodeById(id) {
    for (var i = 0; i < NODES.length; i++) if (NODES[i].id === id) return NODES[i];
    return null;
  }

  /* ==========================================================================
   * 3. Reaction edges
   *    fluxKey indexes MODEL.solve().v; kind: gly | gng | boundary
   * ======================================================================== */
  var EDGES = [
    /* ---- Glycolysis ①–⑩ (blue solid) ---- */
    // ① GK: GLU → G6P (vertical, x=164)
    { id: 'E01', fluxKey: 'GK', kind: 'gly', step: '①', enzyme: 'GK',
      from: null, fromPt: { x: 164, y: 114 }, to: null, toPt: { x: 164, y: 251 },
      labelAt: { x: 186, y: 186 } },

    // ② PGI: G6P ⇌ F6P
    { id: 'E02', fluxKey: 'PGI', kind: 'gly', step: '②', enzyme: 'PGI',
      from: 'G6P', to: 'F6P', rev: true, labelAt: { x: 264, y: 260 } },

    // ③ PFK-1: F6P → F16BP
    { id: 'E03', fluxKey: 'PFK1', kind: 'gly', step: '③', enzyme: 'PFK-1',
      from: 'F6P', to: 'F16BP', labelAt: { x: 463, y: 260 } },

    // ④ Aldolase B: F16BP ⇌ DHAP + G3P (vertical down)
    { id: 'E04', fluxKey: 'ALD', kind: 'gly', step: '④', enzyme: 'Aldolase B',
      from: 'F16BP', to: 'DHAP', rev: true, labelAt: { x: 610, y: 320 } },

    // ⑤ TIM: DHAP ⇌ G3P (leftwards)
    { id: 'E05', fluxKey: 'TIM', kind: 'gly', step: '⑤', enzyme: 'TIM',
      from: 'DHAP', to: 'G3P', rev: true, labelAt: { x: 467, y: 384 } },

    // ⑥ GAPDH: G3P ⇌ 1,3BPG (leftwards)
    { id: 'E06', fluxKey: 'GAPDH', kind: 'gly', step: '⑥', enzyme: 'GAPDH',
      from: 'G3P', to: 'BPG13', rev: true, labelAt: { x: 263, y: 384 } },

    // ⑦ PGK: 1,3BPG ⇌ 3PG (vertical down)
    { id: 'E07', fluxKey: 'PGK', kind: 'gly', step: '⑦', enzyme: 'PGK',
      from: 'BPG13', to: 'PG3', rev: true, labelAt: { x: 176, y: 458 } },

    // ⑧ PGM: 3PG ⇌ 2PG (rightwards)
    { id: 'E08', fluxKey: 'PGM', kind: 'gly', step: '⑧', enzyme: 'PGM',
      from: 'PG3', to: 'PG2', rev: true, labelAt: { x: 261, y: 508 } },

    // ⑨ Enolase: 2PG ⇌ PEP (rightwards)
    { id: 'E09', fluxKey: 'ENO', kind: 'gly', step: '⑨', enzyme: 'Enolase',
      from: 'PG2', to: 'PEP', rev: true, labelAt: { x: 467, y: 508 } },

    // ⑩ PK-L: PEP → PYR (vertical down)
    { id: 'E10', fluxKey: 'PK', kind: 'gly', step: '⑩', enzyme: 'PK-L',
      from: 'PEP', to: 'PYR', labelAt: { x: 620, y: 576 } },

    /* ---- 4 gluconeogenic bypasses (orange dashed, opposite direction) ---- */
    // Bypass 1 G6Pase: G6P → ER lumen → glucose (out of the cell, into blood)
    { id: 'B1', fluxKey: 'G6Pase', kind: 'gng', enzyme: 'G6Pase',
      from: null, fromPt: { x: 105, y: 272 },
      via: [{ x: 85, y: 272 }, { x: 85, y: 114 }],
      to: null, toPt: { x: 122, y: 114 },
      label: 'G6Pase', labelAt: { x: 85, y: 191 } },

    // Bypass 3 FBPase-1: F1,6BP → F6P (arc above the nodes)
    { id: 'B3', fluxKey: 'FBPase1', kind: 'gng', enzyme: 'FBPase-1',
      from: 'F16BP', via: [{ x: 569, y: 232 }, { x: 365, y: 232 }], to: 'F6P',
      label: 'FBPase-1', labelAt: { x: 467, y: 216 } },

    // Bypass 10a PC: PYR → OAA (into the mitochondrion)
    { id: 'B10a', fluxKey: 'PC', kind: 'gng', enzyme: 'PC',
      from: 'PYR', to: 'OAA', label: 'PC', labelAt: { x: 440, y: 612 } },

    // Bypass 10b PEPCK: OAA → (shuttle out of mitochondrion) → PEP
    { id: 'B10b', fluxKey: 'PEPCK', kind: 'gng', enzyme: 'PEPCK',
      from: 'OAA', to: 'PEP', label: 'PEPCK', labelAt: { x: 480, y: 574 } },

    /* ---- Boundaries (grey dotted, not expanded) ---- */
    { id: 'X1', kind: 'boundary', fluxKey: 'GLY',
      from: null, fromPt: { x: 24, y: 272 }, to: 'G6P',
      label: 'Glycogen', labelAt: { x: 62, y: 256 } },

    { id: 'X2', kind: 'boundary', fluxKey: 'LAC',
      from: null, fromPt: { x: 569, y: 698 }, to: 'PYR',
      label: 'Lactate/Ala', labelAt: { x: 622, y: 682 } },

    { id: 'X3', kind: 'boundary', fluxKey: 'TCA',
      from: 'PYR', to: null, toPt: { x: 700, y: 632 },
      label: '→ TCA', labelAt: { x: 692, y: 614 } }
  ];

  /* ==========================================================================
   * 4. Utilities
   * ======================================================================== */
  function svgEl(name, attrs) {
    var e = document.createElementNS(NS, name);
    if (attrs) {
      for (var k in attrs) {
        if (attrs[k] === undefined || attrs[k] === null) continue;
        e.setAttribute(k, attrs[k]);
      }
    }
    return e;
  }
  function txt(e, s) { e.textContent = s; return e; }

  function fluxWidth(v) {
    var a = Math.abs(v == null || !isFinite(v) ? 0 : v);
    if (a < 1e-9) return 1.2;
    return 1.6 + 4.4 * Math.min(1, Math.sqrt(a / 0.7));
  }

  /* ==========================================================================
   * 5. Geometry
   * ======================================================================== */
  function nodeAnchor(node, toward) {
    var dx = toward.x - node.cx, dy = toward.y - node.cy;
    if (Math.abs(dx) < 1e-9 && Math.abs(dy) < 1e-9) return { x: node.cx, y: node.cy };
    var hw = node.w / 2, hh = node.h / 2;
    var sx = dx === 0 ? Infinity : hw / Math.abs(dx);
    var sy = dy === 0 ? Infinity : hh / Math.abs(dy);
    var s = Math.min(sx, sy);
    return { x: node.cx + dx * s, y: node.cy + dy * s };
  }

  function edgeGeometry(edge) {
    var pts = [];
    var a = edge.from ? nodeById(edge.from) : null;
    var b = edge.to ? nodeById(edge.to) : null;
    var via = edge.via || [];
    var endHint = edge.toPt || (b ? { x: b.cx, y: b.cy } : null);

    if (a) {
      pts.push(nodeAnchor(a, via.length ? via[0] : endHint));
    } else if (edge.fromPt) {
      pts.push({ x: edge.fromPt.x, y: edge.fromPt.y });
    }
    for (var i = 0; i < via.length; i++) pts.push({ x: via[i].x, y: via[i].y });
    if (b) {
      var lastFrom = pts.length ? pts[pts.length - 1] : { x: 0, y: 0 };
      pts.push(nodeAnchor(b, lastFrom));
    } else if (edge.toPt) {
      pts.push({ x: edge.toPt.x, y: edge.toPt.y });
    }
    return pts;
  }

  function pathD(pts) {
    if (!pts.length) return '';
    var d = 'M' + pts[0].x + ',' + pts[0].y;
    for (var i = 1; i < pts.length; i++) d += 'L' + pts[i].x + ',' + pts[i].y;
    return d;
  }

  /* ==========================================================================
   * 6. Edge drawing
   * ======================================================================== */
  function arrowHead(tip, ang, len, w, color) {
    var p1 = {
      x: tip.x - len * Math.cos(ang) + w * Math.sin(ang),
      y: tip.y - len * Math.sin(ang) - w * Math.cos(ang)
    };
    var p2 = {
      x: tip.x - len * Math.cos(ang) - w * Math.sin(ang),
      y: tip.y - len * Math.sin(ang) + w * Math.cos(ang)
    };
    var head = svgEl('path', {
      d: 'M' + tip.x + ',' + tip.y + 'L' + p1.x + ',' + p1.y + 'L' + p2.x + ',' + p2.y + 'Z',
      fill: color, stroke: 'none'
    });
    head.setAttribute('class', 'edge-head');
    return head;
  }

  function drawEdge(g, edge, v) {
    var pts = edgeGeometry(edge);
    if (pts.length < 2) return null;

    var dir = (v == null || !isFinite(v)) ? 1 : (v >= 0 ? 1 : -1);
    if (edge.kind === 'boundary') dir = 1;

    var drawPts = dir > 0 ? pts : pts.slice().reverse();
    var width = fluxWidth(v);
    var color = edge.kind === 'gly' ? COLOR.gly
      : edge.kind === 'gng' ? COLOR.gng : COLOR.edge;
    var dash = edge.kind === 'gng' ? '7 5'
      : edge.kind === 'boundary' ? '2 4' : null;

    var hit = svgEl('path', {
      d: pathD(drawPts), fill: 'none', stroke: 'transparent',
      'stroke-width': Math.max(width + 12, 14), 'stroke-linecap': 'round'
    });
    hit.setAttribute('class', 'edge-hit');
    g.appendChild(hit);

    var line = svgEl('path', {
      d: pathD(drawPts), fill: 'none', stroke: color,
      'stroke-width': width, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'
    });
    if (dash) line.setAttribute('stroke-dasharray', dash);
    line.setAttribute('class', 'edge-line');
    g.appendChild(line);

    var tip = drawPts[drawPts.length - 1];
    var prev = drawPts[drawPts.length - 2];
    var ang = Math.atan2(tip.y - prev.y, tip.x - prev.x);
    var headLen = 7 + width * 1.1;
    var headW = 4.2 + width * 0.55;
    g.appendChild(arrowHead(tip, ang, headLen, headW, color));

    if (edge.rev) {
      var tip2 = drawPts[0], next2 = drawPts[1];
      var ang2 = Math.atan2(tip2.y - next2.y, tip2.x - next2.x);
      var h2 = arrowHead(tip2, ang2, headLen * 0.62, headW * 0.62, color);
      h2.setAttribute('opacity', '0.8');
      g.appendChild(h2);
    }

    return { pts: drawPts, width: width, color: color };
  }

  /* ==========================================================================
   * 7. Edge labels
   * ======================================================================== */
  function drawEdgeLabels(g, edge, geom, v) {
    if (!geom) return;

    var mainParts = [];
    if (edge.step) mainParts.push(edge.step);
    if (edge.enzyme) mainParts.push(edge.enzyme);
    var main = mainParts.join(' ');
    var fluxStr = (v != null && isFinite(v) && edge.kind !== 'boundary')
      ? Math.abs(v).toFixed(2) : null;

    var anchor = edge.labelAt
      ? { x: edge.labelAt.x, y: edge.labelAt.y }
      : centroid(geom.pts);

    var gLbl = svgEl('g', { 'pointer-events': 'none' });
    gLbl.setAttribute('class', 'edge-label');

    var isB = edge.kind === 'boundary';
    var line1 = edge.label || main;
    var y0 = anchor.y;

    if (line1) {
      var t1 = svgEl('text', {
        x: anchor.x, y: y0, 'text-anchor': 'middle',
        'font-size': isB ? 9.5 : 10.5,
        'font-weight': isB ? 400 : 600,
        fill: isB ? COLOR.ink3 : geom.color,
        'font-family': 'inherit'
      });
      txt(t1, line1);
      gLbl.appendChild(t1);
    }

    if (fluxStr) {
      var t2 = svgEl('text', {
        x: anchor.x, y: y0 + (line1 ? 11 : 0), 'text-anchor': 'middle',
        'font-size': 9, fill: COLOR.ink3, 'font-family': 'inherit'
      });
      txt(t2, fluxStr);
      gLbl.appendChild(t2);
    }

    g.appendChild(gLbl);
  }

  function centroid(pts) {
    var x = 0, y = 0;
    for (var i = 0; i < pts.length; i++) { x += pts[i].x; y += pts[i].y; }
    return { x: x / pts.length, y: y / pts.length };
  }

  /* ==========================================================================
   * 8. Nodes
   * ======================================================================== */
  function drawNode(g, node, selected) {
    var gN = svgEl('g', { 'data-id': 'met:' + node.id });
    gN.setAttribute('class', 'node');

    var box = svgEl('rect', {
      x: node.cx - node.w / 2, y: node.cy - node.h / 2,
      width: node.w, height: node.h, rx: 5, ry: 5,
      fill: COLOR.nodeFill, stroke: COLOR.nodeStroke,
      'stroke-width': node.tier === 1 ? 1.8 : 1.3
    });
    box.setAttribute('class', 'node-box');
    gN.appendChild(box);

    var t1 = svgEl('text', {
      x: node.cx, y: node.cy - 1, 'text-anchor': 'middle',
      'font-size': node.abbr.length > 9 ? 10.5 : 12,
      'font-weight': 700, fill: COLOR.ink, 'font-family': 'inherit'
    });
    txt(t1, node.abbr);
    gN.appendChild(t1);

    var t2 = svgEl('text', {
      x: node.cx, y: node.cy + 12, 'text-anchor': 'middle',
      'font-size': 9, fill: COLOR.ink3, 'font-family': 'inherit'
    });
    txt(t2, node.zh);
    gN.appendChild(t2);

    if (selected) gN.classList.add('is-selected');
    g.appendChild(gN);
  }

  /* ==========================================================================
   * 9. Compartments / title / legend / notes
   * ======================================================================== */
  function drawCompartment(g, cp) {
    g.appendChild(svgEl('rect', {
      x: cp.x, y: cp.y, width: cp.w, height: cp.h, rx: 8, ry: 8,
      fill: cp.fill, stroke: COLOR.line,
      'stroke-width': cp.id === 'cell' ? 1.4 : 1
    }));

    var t = svgEl('text', {
      x: cp.x + 9, y: cp.y + 15, 'font-size': 10, 'font-weight': 600,
      fill: COLOR.ink3, 'font-family': 'inherit'
    });
    txt(t, cp.sub ? cp.label + '  ' + cp.sub : cp.label);
    g.appendChild(t);
  }

  function drawTitle(g) {
    var t = svgEl('text', {
      x: 16, y: 24, 'font-size': 14, 'font-weight': 700,
      fill: COLOR.ink, 'font-family': 'inherit'
    });
    txt(t, 'Hepatocyte: glucose ⇄ pyruvate (10 glycolytic steps + 4 gluconeogenic bypasses)');
    g.appendChild(t);

    var s = svgEl('text', {
      x: 16, y: 40, 'font-size': 10, fill: COLOR.ink3, 'font-family': 'inherit'
    });
    txt(s, 'Arrow direction = net flux, line width ∝ flux; values in µmol·min⁻¹·g⁻¹ liver; default blood glucose 5.0 mM (fasting)');
    g.appendChild(s);
  }

  function drawLegend(g) {
    var x = 732, y = 152, w = 254, h = 196;

    g.appendChild(svgEl('rect', {
      x: x, y: y, width: w, height: h, rx: 6, ry: 6,
      fill: '#ffffff', stroke: COLOR.line, 'stroke-width': 1
    }));

    var t = svgEl('text', {
      x: x + 10, y: y + 17, 'font-size': 10, 'font-weight': 700,
      fill: COLOR.ink2, 'font-family': 'inherit'
    });
    txt(t, 'Legend');
    g.appendChild(t);

    var items = [
      { c: COLOR.gly, dash: null, w: 2.4, label: 'Glycolysis (10 steps, ①–⑩)' },
      { c: COLOR.gng, dash: '7 5', w: 2.4, label: 'Gluconeogenic bypass (4 steps)' },
      { c: COLOR.edge, dash: '2 4', w: 1.6, label: 'Boundary input/output (not expanded)' },
      { c: COLOR.gly, dash: null, w: 2.4, label: '⇄ reversible step (②④⑤⑥⑦⑧⑨)' },
      { c: COLOR.ink3, dash: null, w: 1.4, label: 'Thin = small flux' },
      { c: COLOR.ink3, dash: null, w: 5.2, label: 'Thick = large flux' }
    ];
    for (var i = 0; i < items.length; i++) {
      var iy = y + 38 + i * 20;
      var ln = svgEl('line', {
        x1: x + 11, y1: iy, x2: x + 39, y2: iy,
        stroke: items[i].c, 'stroke-width': items[i].w, 'stroke-linecap': 'round'
      });
      if (items[i].dash) ln.setAttribute('stroke-dasharray', items[i].dash);
      g.appendChild(ln);
      var tl = svgEl('text', {
        x: x + 45, y: iy + 3.5, 'font-size': 9,
        fill: COLOR.ink2, 'font-family': 'inherit'
      });
      txt(tl, items[i].label);
      g.appendChild(tl);
    }
  }

  function drawSideNotes(g) {
    var x = 732, y = 362, w = 254, h = 180;

    g.appendChild(svgEl('rect', {
      x: x, y: y, width: w, height: h, rx: 6, ry: 6,
      fill: '#fcfcfc', stroke: COLOR.line, 'stroke-width': 1
    }));

    var t = svgEl('text', {
      x: x + 10, y: y + 17, 'font-size': 10, 'font-weight': 700,
      fill: COLOR.ink2, 'font-family': 'inherit'
    });
    txt(t, 'How to read this map');
    g.appendChild(t);

    var lines = [
      'In the fasting state (glucose 5.0 mM)',
      'the net flow through the 7 shared steps',
      'runs bottom-up / right-to-left — that is',
      'the gluconeogenic direction, so their',
      'arrows are reversed.',
      '',
      'Glucose ↑ → glucokinase uptake ↑ and',
      'F-2,6-BP ↑ → glycolysis strengthens,',
      'gluconeogenesis is suppressed, and net',
      'hepatic output falls; at high enough',
      'glucose the liver switches from output',
      'to uptake.',
      '',
      'Hormones are not in the model;',
      'enzyme expression is constant.'
    ];
    for (var i = 0; i < lines.length; i++) {
      var tl = svgEl('text', {
        x: x + 10, y: y + 36 + i * 10.5, 'font-size': 8.2,
        fill: COLOR.ink2, 'font-family': 'inherit'
      });
      txt(tl, lines[i]);
      g.appendChild(tl);
    }
  }

  function drawAnnotations(g) {
    var a = svgEl('text', {
      x: 720, y: 700, 'text-anchor': 'end', 'font-size': 8.5,
      fill: COLOR.ink3, 'font-family': 'inherit'
    });
    txt(a, 'Reference state: adult fasted 12 h · hepatic glucose output 0.50 µmol·min⁻¹·g⁻¹ · gluconeogenesis ≈ 50%');
    g.appendChild(a);
  }

  /* ==========================================================================
   * 10. Public API
   * ======================================================================== */
  var FLUX2RXN = {
    GK: 'R01', PGI: 'R02', PFK1: 'R03', ALD: 'R04', TIM: 'R05',
    GAPDH: 'R06', PGK: 'R07', PGM: 'R08', ENO: 'R09', PK: 'R10',
    G6Pase: 'R11', FBPase1: 'R12', PC: 'R13', PEPCK: 'R14',
    GLY: null, LAC: null, TCA: null
  };

  function clear(svg) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
  }

  function fluxOf(sol, key) {
    if (!sol || !sol.v || !key) return null;
    var v = sol.v[key];
    return (v == null || !isFinite(v)) ? null : v;
  }

  function render(svg, state) {
    state = state || {};
    var sol = state.sol || null;
    var sel = state.selected || null;

    clear(svg);
    svg.setAttribute('viewBox', '0 0 ' + VIEW.w + ' ' + VIEW.h);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');

    svg.appendChild(svgEl('rect', {
      x: 0, y: 0, width: VIEW.w, height: VIEW.h, fill: '#ffffff'
    }));

    drawTitle(svg);

    var gCp = svgEl('g');
    svg.appendChild(gCp);
    COMPARTMENTS.forEach(function (cp) { drawCompartment(gCp, cp); });

    var gE = svgEl('g');
    svg.appendChild(gE);
    EDGES.forEach(function (edge) {
      // Backbone/bypass edges → reaction entries R01–R14;
      // boundary edges (glycogen/lactate/TCA) have no standalone reaction entry,
      // so clicking one opens the pathway entry that discusses these interfaces.
      var rxn = FLUX2RXN[edge.fluxKey];
      var dataId = rxn ? 'rxn:' + rxn : 'pw:PW-GLY';
      var g = svgEl('g', { 'data-id': dataId });
      g.setAttribute('class', 'edge' + (rxn ? '' : ' is-boundary'));
      var v = fluxOf(sol, edge.fluxKey);
      var geom = drawEdge(g, edge, v);
      gE.appendChild(g);
      drawEdgeLabels(gE, edge, geom, v);
    });

    var gN = svgEl('g');
    svg.appendChild(gN);
    NODES.forEach(function (n) {
      drawNode(gN, n, !!sel && sel.kind === 'metabolites' && sel.id === n.id);
    });

    drawLegend(svg);
    drawSideNotes(svg);
    drawAnnotations(svg);
  }

  function updateFlux(svg, sol, selected) {
    if (!sol) return;
    render(svg, { sol: sol, selected: selected || null });
  }

  function highlight(svg, kind, id) {
    var nodes = svg.querySelectorAll('.node');
    for (var i = 0; i < nodes.length; i++) {
      var nid = nodes[i].getAttribute('data-id');
      nodes[i].classList.toggle('is-selected', !!(kind === 'metabolites' && nid === 'met:' + id));
    }
    var edges = svg.querySelectorAll('.edge');
    for (var j = 0; j < edges.length; j++) {
      var eid = edges[j].getAttribute('data-id');
      edges[j].classList.toggle('is-selected', !!(kind === 'reactions' && eid === 'rxn:' + id));
    }
  }

  function focus(svg, kind, id) { /* single-page map: nothing to scroll to */ }

  function fit(svg) {
    svg.setAttribute('viewBox', '0 0 ' + VIEW.w + ' ' + VIEW.h);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
  }

  root.DIAGRAM = {
    render: render,
    updateFlux: updateFlux,
    highlight: highlight,
    focus: focus,
    fit: fit,
    VIEW: VIEW,
    NODES: NODES,
    EDGES: EDGES,
    COMPARTMENTS: COMPARTMENTS,
    fluxWidth: fluxWidth,
    edgeGeometry: edgeGeometry,
    nodeById: nodeById,
    FLUX2RXN: FLUX2RXN
  };
})(typeof window !== 'undefined' ? window : globalThis);
