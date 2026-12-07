/* =============================================================================
 * app.js — state management, rendering, explanation panel, controls
 * Depends on: window.MODEL (model.js), window.CONTENT (content.js), window.DIAGRAM (diagram.js)
 * Plain ES5; runs by double-clicking index.html; no network requests.
 * ========================================================================== */
(function () {
  'use strict';

  var M = window.MODEL;
  var C = window.CONTENT || {};
  var D = window.DIAGRAM || null;

  /* ==========================================================================
   * 1. Global state
   * ======================================================================== */
  var state = {
    glc: 5.0,
    sol: null,
    tab: 'metabolites',
    selected: null,          // { kind: 'metabolites'|'reactions'|'enzymes'|'pathways', id: '...' }
    knockout: [],            // ['G6Pase', ...]
    drugs: [],               // [{ id, conc }]
    chartShown: false
  };

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  /* ==========================================================================
   * 2. Evaluation: turn state into a MODEL `mod` argument
   * ======================================================================== */
  function buildMod() {
    var mod = {};
    if (state.knockout.length) mod.knockout = state.knockout.slice();
    if (state.drugs.length) {
      mod.drugs = state.drugs.map(function (d) {
        var info = findDrug(d.id);
        return {
          target: info.target,
          mech: info.mech,
          conc: d.conc,
          ic50: info.ic50_uM,
          h: info.h || 1
        };
      });
    }
    return (mod.knockout || mod.drugs) ? mod : null;
  }

  function recompute() {
    try {
      state.sol = M.solve(state.glc, buildMod());
    } catch (err) {
      // If the solve fails under extreme settings, fall back to the untouched solution
      // so the interface never goes blank.
      state.sol = M.solve(state.glc, null);
      state.sol._fallback = true;
    }
    return state.sol;
  }

  /* ==========================================================================
   * 3. Status chips + flux table + energy box
   * ======================================================================== */
  var FLUX_ROWS = [
    { key: 'GK',      label: 'GK glucokinase (hepatic uptake)' },
    { key: 'GLY',     label: 'Glycogen → G6P (boundary)' },
    { key: 'G6Pase',  label: 'G6Pase glucose release' },
    { key: 'PFK1',    label: 'PFK-1 (glycolysis master site)' },
    { key: 'FBPase1', label: 'FBPase-1 (gluconeogenesis master site)' },
    { key: 'PEPCK',   label: 'PEPCK + PC (gluconeogenic entry)' },
    { key: 'PK',      label: 'PK-L pyruvate kinase' },
    { key: 'LAC',     label: 'Lactate/alanine ⇌ pyruvate' },
    { key: 'TCA',     label: 'Pyruvate → TCA (boundary)' }
  ];

  function renderStatus() {
    var sol = state.sol, net = sol.net;
    $('chip-glc').innerHTML = 'Blood glucose <b>' + state.glc.toFixed(1) + '</b> mM';
    var hgo = net.HGO;
    $('chip-hgo').innerHTML = 'Net hepatic glucose output <b>' + (hgo >= 0 ? '+' : '') + hgo.toFixed(2) + '</b>';

    var sc;
    if (state.glc < 4.2) sc = 'Hypoglycaemia · output enhanced';
    else if (state.glc <= 5.8) sc = 'Fasting · glucose output';
    else if (state.glc <= 8.5) sc = 'Postprandial · output reduced';
    else sc = 'Hyperglycaemia · trending to uptake';
    $('chip-scenario').textContent = sc;

    var tbody = $('flux-table').querySelector('tbody');
    tbody.innerHTML = '';
    FLUX_ROWS.forEach(function (row) {
      var v = sol.v[row.key];
      var tr = el('tr');
      tr.appendChild(el('td', null, row.label));

      var dirCell = el('td', 'flux-dir');
      var valCell = el('td', 'flux-val');

      if (v == null || !isFinite(v)) {
        valCell.textContent = '—';
        valCell.className = 'flux-val flux-zero';
      } else {
        var eps = 1e-9;
        var cls = v > eps ? 'flux-pos' : (v < -eps ? 'flux-neg' : 'flux-zero');
        valCell.textContent = (v >= 0 ? '+' : '') + v.toFixed(2);
        valCell.className = 'flux-val ' + cls;
        dirCell.textContent = v > eps ? '→ gly' : (v < -eps ? '← gng' : '—');
        dirCell.className = 'flux-dir ' + cls;
      }
      tr.appendChild(valCell);
      tr.appendChild(dirCell);
      tbody.appendChild(tr);
    });
  }

  function renderEnergy() {
    var sol = state.sol;
    var box = $('energy-box');
    box.innerHTML = '';
    var net = sol.net;

    var hgoRow = el('div', 'energy-row');
    hgoRow.appendChild(el('span', null, 'Net hepatic glucose output (HGO)'));
    hgoRow.appendChild(el('b', null, (net.HGO >= 0 ? '+' : '') + net.HGO.toFixed(2) + ' µmol/min/g'));
    box.appendChild(hgoRow);

    var gRow = el('div', 'energy-row');
    gRow.appendChild(el('span', null, 'Net glycolytic flux (PFK-1 − FBPase-1)'));
    gRow.appendChild(el('b', null, (net.glycol >= 0 ? '+' : '') + net.glycol.toFixed(2)));
    box.appendChild(gRow);

    var frac = sol.v.G6Pase > 1e-9 ? (net.gngC6 / sol.v.G6Pase * 100) : 0;
    var fRow = el('div', 'energy-row');
    fRow.appendChild(el('span', null, 'Gluconeogenic share of glucose output'));
    fRow.appendChild(el('b', null, frac.toFixed(0) + ' %'));
    box.appendChild(fRow);

    var cycRow = el('div', 'energy-row');
    cycRow.appendChild(el('span', null, 'PFK-1/FBPase-1 substrate cycle'));
    cycRow.appendChild(el('b', null, net.cycle.toFixed(2) + ' (futile cycling)'));
    box.appendChild(cycRow);

    var p = el('p', 'ctrl-note');
    p.textContent = 'Glycolysis, glucose → 2 pyruvate: net 2 ATP + 2 NADH. ' +
      'Gluconeogenesis, 2 pyruvate → 1 glucose: costs 4 ATP + 2 GTP + 2 NADH ' +
      '(6 high-energy phosphates in total). The two cannot run net at the same time; ' +
      'blood glucose and F-2,6-BP decide the direction.';
    box.appendChild(p);
  }

  /* ==========================================================================
   * 4. Explanation panel
   * ======================================================================== */
  var KIND_LABEL = {
    metabolites: 'Metabolite', reactions: 'Reaction', enzymes: 'Enzyme / transporter',
    pathways: 'Pathway', glossary: 'Term'
  };

  function renderInfo() {
    var body = $('info-body'), entry = $('entry'), empty = $('empty-state');

    if (!state.selected) {
      empty.hidden = false;
      entry.hidden = true;
      return;
    }
    var kind = state.selected.kind, id = state.selected.id;
    var bucket = C[kind] || {};
    var item = bucket[id];

    if (!item) {
      empty.hidden = false;
      entry.hidden = true;
      empty.innerHTML = '';
      empty.appendChild(el('p', 'empty-title', 'Entry not found: ' + id));
      empty.appendChild(el('p', null, 'This entry is not present in the current data set; please check the ID.'));
      return;
    }

    empty.hidden = true;
    entry.hidden = false;
    entry.innerHTML = '';
    setTab(kind);

    /* --- Title --- */
    var title = item.name || item.title || id;
    entry.appendChild(el('h3', null, title));

    var subParts = [];
    if (item.name_full) subParts.push(item.name_full);
    if (item.abbr) subParts.push(item.abbr);
    if (kind === 'enzymes' && item.ec) subParts.push('EC ' + item.ec);
    subParts.push(KIND_LABEL[kind] + ' · ' + id);
    entry.appendChild(el('div', 'entry-sub', subParts.join(' · ')));

    /* --- Type-specific fields --- */
    if (kind === 'metabolites') renderMetabolite(entry, item);
    else if (kind === 'reactions') renderReaction(entry, item);
    else if (kind === 'enzymes') renderEnzyme(entry, item);
    else if (kind === 'pathways') renderPathway(entry, item);
    else renderGeneric(entry, item);

    /* --- References --- */
    if (item.refs && item.refs.length) {
      var sec = el('div', 'entry-section');
      sec.appendChild(el('h4', null, 'References'));
      var ul = el('ul', 'refs');
      item.refs.forEach(function (r) { ul.appendChild(el('li', null, r)); });
      sec.appendChild(ul);
      entry.appendChild(sec);
    }

    body.scrollTop = 0;
  }

  function section(entry, heading, textOrNode) {
    var sec = el('div', 'entry-section');
    sec.appendChild(el('h4', null, heading));
    if (typeof textOrNode === 'string') {
      sec.appendChild(el('p', null, textOrNode));
    } else if (textOrNode) {
      sec.appendChild(textOrNode);
    }
    entry.appendChild(sec);
    return sec;
  }

  function kvTable(rows) {
    var t = el('table', 'kv');
    rows.forEach(function (r) {
      if (r[1] == null || r[1] === '') return;
      var tr = el('tr');
      tr.appendChild(el('th', null, r[0]));
      tr.appendChild(el('td', null, String(r[1])));
      t.appendChild(tr);
    });
    return t;
  }

  function tagRow(tags) {
    var wrap = el('div');
    (tags || []).forEach(function (t) {
      wrap.appendChild(el('span', 'tag', t));
    });
    return wrap;
  }

  function renderMetabolite(entry, m) {
    section(entry, 'Function', m.function);
    section(entry, 'Properties', kvTable([
      ['Molecular formula', m.formula],
      ['Predominant form at pH 7.4', m.charge_pH74],
      ['Structure', m.structure],
      ['Location', m.location],
      ['Present in hepatocytes', m.inLiver === false ? 'No' : 'Yes']
    ]));
    if (m.pathways && m.pathways.length) {
      section(entry, 'Pathways', tagRow(m.pathways));
    }
    if (m.notes) section(entry, 'Notes', m.notes);
  }

  function renderReaction(entry, r) {
    var gng = r.pathway && /GNG|gluconeogenesis/i.test(String(r.pathway));
    var eq = el('div', 'eq' + (gng ? ' is-gng' : ''), r.equation || '');
    entry.appendChild(eq);

    section(entry, 'Catalysis and location', kvTable([
      ['Enzyme', r.enzyme],
      ['EC', r.ec],
      ['Cofactors', (r.cofactors || []).join(', ')],
      ['Location', r.location],
      ['Pathway', r.pathway],
      ['Reversibility', r.reversible === false ? 'Physiologically irreversible'
        : (r.reversible === true ? 'Reversible (near equilibrium)' : r.reversible)],
      ['ΔG°′', r.dG0_kJ == null ? 'not listed in the textbook (only the two-step sum is given)'
        : (r.dG0_kJ + ' kJ/mol')]
    ]));

    if (r.regulation) section(entry, 'Regulation', r.regulation);
    if (r.inhibitors) section(entry, 'Inhibitors / drugs', r.inhibitors);
    if (r.note) section(entry, 'Key points', r.note);

    var fluxInfo = reactionFlux(r);
    if (fluxInfo) section(entry, 'Flux in the current model', fluxInfo);
  }

  var REACTION_FLUX_KEY = {
    R01: 'GK', R02: 'PGI', R03: 'PFK1', R04: 'ALD', R05: 'TIM',
    R06: 'GAPDH', R07: 'PGK', R08: 'PGM', R09: 'ENO', R10: 'PK',
    R11: 'G6Pase', R12: 'FBPase1', R13: 'PC', R14: 'PEPCK'
  };

  function reactionFlux(r) {
    var id = r.id || r._id;
    if (!id) {
      var bucket = C.reactions || {};
      for (var k in bucket) if (bucket[k] === r) { id = k; break; }
    }
    var key = REACTION_FLUX_KEY[id];
    if (!key || !state.sol) return null;
    var v = state.sol.v[key];
    if (v == null || !isFinite(v)) return null;

    var wrap = el('div');
    var dir = v > 1e-9 ? 'glycolytic direction (forward)'
      : (v < -1e-9 ? 'gluconeogenic direction (reverse)' : 'essentially zero');
    wrap.appendChild(el('p', null,
      'v = ' + (v >= 0 ? '+' : '') + v.toFixed(3) + ' µmol·min⁻¹·g⁻¹  →  ' + dir));
    var note = el('p', 'ctrl-note');
    note.textContent = 'Sign convention: positive = glucose→pyruvate, negative = gluconeogenic. ' +
      'For reversible steps the sign follows from the mass-action ratio relative to the equilibrium constant.';
    wrap.appendChild(note);
    return wrap;
  }

  function renderEnzyme(entry, e) {
    section(entry, 'Function and location', kvTable([
      ['EC', e.ec],
      ['Subunit / structure', e.subunit],
      ['Prosthetic group / cofactor', e.cofactor],
      ['Location', e.location],
      ['Cell type', e.celltype],
      ['kcat', e.kcat]
    ]));

    if (e.km && e.km.length) {
      var rows = e.km.map(function (k) {
        return [k.s, k.v + (k.u ? ' ' + k.u : '') + (k.src ? '  (' + k.src + ')' : '')];
      });
      section(entry, 'Km / K0.5', kvTable(rows));
    }

    if (e.regulation) section(entry, 'Allosteric and covalent regulation', e.regulation);
    if (e.inhibitors) section(entry, 'Inhibitors / drugs', e.inhibitors);
    if (e.note) section(entry, 'Key points', e.note);

    var status = enzymeStatus(e);
    if (status) section(entry, 'State in the current model', status);
  }

  var ENZYME_KEY = {
    'GK': 'GK', 'PGI': 'PGI', 'PFK1': 'PFK1', 'ALDOB': 'ALD',
    'TIM': 'TIM', 'GAPDH': 'GAPDH', 'PGK': 'PGK', 'PGM': 'PGM',
    'ENO': 'ENO', 'PKL': 'PK', 'G6Pase': 'G6Pase',
    'FBPase1': 'FBPase1', 'PC': 'PC', 'PEPCK': 'PEPCK'
  };

  function enzymeStatus(e) {
    var key = null;
    var bucket = C.enzymes || {};
    for (var k in bucket) if (bucket[k] === e) { key = k; break; }
    var flux = ENZYME_KEY[key];
    if (!flux) return null;

    var wrap = el('div');
    var ko = state.knockout.indexOf(flux) >= 0;
    var suppressed = state.drugs.filter(function (d) {
      var info = findDrug(d.id);
      return info && info.target === flux;
    });

    if (ko) {
      wrap.appendChild(el('p', null, 'Currently knocked out: Vmax = 0, this step is fully blocked.'));
    } else if (suppressed.length) {
      var lines = suppressed.map(function (d) {
        var info = findDrug(d.id);
        return info.name + ' at ' + d.conc + ' µM (IC₅₀ ' + info.ic50_uM + ' µM)';
      });
      wrap.appendChild(el('p', null, 'Currently inhibited by drug: ' + lines.join('; ') + '.'));
    } else {
      wrap.appendChild(el('p', null, 'No intervention: Vmax is at its reference-calibrated value.'));
    }
    return wrap;
  }

  function renderPathway(entry, p) {
    section(entry, 'Function', p.function);
    section(entry, 'Start/end and location', kvTable([
      ['Start and end', p.start_end],
      ['Key enzymes', (p.key_enzymes || []).join(', ')],
      ['Cell types', p.cells],
      ['Compartment', p.compartment],
      ['Interfaces with other pathways', p.interfaces]
    ]));
    if (p.energy) section(entry, 'Energy balance', p.energy);
    if (p.regulation) section(entry, 'Regulation', p.regulation);
    if (p.note) section(entry, 'Key points', p.note);
  }

  function renderGeneric(entry, item) {
    if (item.role) section(entry, 'Role', item.role);
    if (item.function) section(entry, 'Function', item.function);
    if (item.note) section(entry, 'Notes', item.note);
  }

  /* ==========================================================================
   * 5. Tabs
   * ======================================================================== */
  function setTab(kind) {
    if (!kind) return;
    state.tab = kind;
    var tabs = document.querySelectorAll('.tab');
    for (var i = 0; i < tabs.length; i++) {
      tabs[i].classList.toggle('is-active', tabs[i].getAttribute('data-tab') === kind);
      tabs[i].setAttribute('aria-selected', tabs[i].getAttribute('data-tab') === kind ? 'true' : 'false');
    }
  }

  function onTabClick(kind) {
    setTab(kind);
    if (!state.selected || state.selected.kind !== kind) {
      var bucket = C[kind] || {};
      var keys = Object.keys(bucket);
      if (keys.length) select(kind, keys[0], false);
    }
  }

  /* ==========================================================================
   * 6. Selection + highlighting
   * ======================================================================== */
  function select(kind, id, fromMap) {
    state.selected = { kind: kind, id: id };
    renderInfo();
    if (D && D.highlight) D.highlight($('map'), kind, id);
    if (!fromMap && D && D.focus) D.focus($('map'), kind, id);
  }

  /* Map clicks: data-id looks like "met:G6P" / "rxn:R01" / "enz:GK" / "pw:PW-GLY" */
  function onMapClick(ev) {
    var t = ev.target;
    while (t && t !== document && !(t.getAttribute && t.getAttribute('data-id'))) {
      t = t.parentNode;
    }
    if (!t || t === document || !t.getAttribute) return;
    var raw = t.getAttribute('data-id');
    if (!raw) return;
    var parts = raw.split(':');
    if (parts.length !== 2) return;
    var kindMap = { met: 'metabolites', rxn: 'reactions', enz: 'enzymes', pw: 'pathways', gl: 'glossary' };
    var kind = kindMap[parts[0]];
    if (!kind) return;
    select(kind, parts[1], true);
  }

  /* ==========================================================================
   * 7. Search
   * ======================================================================== */
  var searchIndex = null;

  function buildSearchIndex() {
    var idx = [];
    function push(kind, id, item) {
      var names = [];
      if (item.name) names.push(item.name);
      if (item.name_full) names.push(item.name_full);
      if (item.title) names.push(item.title);
      if (item.abbr) names.push(item.abbr);
      if (item.enzyme) names.push(item.enzyme);
      names.push(id);
      var hay = names.join(' ').toLowerCase();
      idx.push({ kind: kind, id: id, label: item.name || item.title || id, hay: hay });
    }
    ['metabolites', 'reactions', 'enzymes', 'pathways', 'glossary'].forEach(function (kind) {
      var b = C[kind] || {};
      for (var id in b) push(kind, id, b[id]);
    });
    searchIndex = idx;
  }

  function doSearch(q) {
    var list = $('search-results');
    q = (q || '').trim().toLowerCase();
    list.innerHTML = '';
    if (!q) { list.hidden = true; return; }
    if (!searchIndex) buildSearchIndex();

    var hits = searchIndex.filter(function (r) { return r.hay.indexOf(q) >= 0; }).slice(0, 12);
    if (!hits.length) {
      var li = el('li');
      li.appendChild(el('span', 'sr-empty', 'No match — try an enzyme (e.g. PFK), an abbreviation (G6P), or a metabolite name'));
      list.appendChild(li);
      list.hidden = false;
      return;
    }
    hits.forEach(function (h) {
      var li = el('li');
      li.appendChild(el('span', null, h.label));
      li.appendChild(el('span', 'sr-kind', KIND_LABEL[h.kind] || h.kind));
      li.addEventListener('click', function () {
        list.hidden = true;
        $('search-input').value = '';
        select(h.kind, h.id, false);
      });
      list.appendChild(li);
    });
    list.hidden = false;
  }

  /* ==========================================================================
   * 8. Knockout panel
   * ======================================================================== */
  var KNOCKABLE = [
    { key: 'GK', label: 'GK glucokinase', sub: 'step ①' },
    { key: 'PGI', label: 'PGI phosphoglucose isomerase', sub: '②' },
    { key: 'PFK1', label: 'PFK-1 phosphofructokinase-1', sub: '③ master site' },
    { key: 'ALD', label: 'Aldolase B', sub: '④' },
    { key: 'TIM', label: 'TIM triose phosphate isomerase', sub: '⑤' },
    { key: 'GAPDH', label: 'GAPDH dehydrogenase', sub: '⑥' },
    { key: 'PGK', label: 'PGK phosphoglycerate kinase', sub: '⑦' },
    { key: 'PGM', label: 'PGM mutase', sub: '⑧' },
    { key: 'ENO', label: 'Enolase', sub: '⑨' },
    { key: 'PK', label: 'PK-L pyruvate kinase', sub: '⑩ master site' },
    { key: 'G6Pase', label: 'G6Pase glucose 6-phosphatase', sub: 'bypass 1 · ER' },
    { key: 'FBPase1', label: 'FBPase-1 fructose bisphosphatase', sub: 'bypass 3' },
    { key: 'PC', label: 'PC pyruvate carboxylase', sub: 'bypass 10a · mitochondrion' },
    { key: 'PEPCK', label: 'PEPCK PEP carboxykinase', sub: 'bypass 10b' }
  ];

  function renderKnockoutList() {
    var wrap = $('ko-list');
    wrap.innerHTML = '';
    KNOCKABLE.forEach(function (k) {
      var lab = el('label', 'ko-item');
      var cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.checked = state.knockout.indexOf(k.key) >= 0;
      cb.addEventListener('change', function () {
        toggleKnockout(k.key, cb.checked);
      });
      lab.appendChild(cb);
      lab.appendChild(el('span', null, k.label));
      lab.appendChild(el('span', 'ko-sub', k.sub));
      wrap.appendChild(lab);
    });
  }

  function toggleKnockout(key, on) {
    var i = state.knockout.indexOf(key);
    if (on && i < 0) state.knockout.push(key);
    if (!on && i >= 0) state.knockout.splice(i, 1);
    recompute();
    refreshAll();
    renderKnockoutResult();
  }

  function renderKnockoutResult() {
    var box = $('ko-result');
    if (!state.knockout.length) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    box.innerHTML = '';

    var base = M.solve(state.glc, null);
    var cur = state.sol;

    var p = el('p');
    p.innerHTML = 'Knocked out: <b>' + state.knockout.join(', ') + '</b>.';
    box.appendChild(p);

    var hgo = cur.net.HGO, hgo0 = base.net.HGO;
    var p2 = el('p');
    p2.innerHTML = 'Net hepatic glucose output: ' + hgo0.toFixed(2) + ' → <b>' + hgo.toFixed(2) + '</b> µmol/min/g.';
    box.appendChild(p2);

    // Largest-relative-change intermediate
    var biggest = null, biggestRatio = 1;
    M.STATES.forEach(function (k) {
      var a = base.C[k], b = cur.C[k];
      if (a > 1e-12 && b > 1e-12) {
        var r = b / a;
        if (Math.abs(Math.log(r)) > Math.abs(Math.log(biggestRatio))) {
          biggestRatio = r; biggest = k;
        }
      }
    });
    if (biggest) {
      var p3 = el('p');
      p3.innerHTML = 'Largest change: <b>' + biggest + '</b> ' +
        base.C[biggest].toFixed(4) + ' → ' + cur.C[biggest].toFixed(4) + ' mM ' +
        '(×' + biggestRatio.toFixed(2) + ').';
      box.appendChild(p3);
    }

    var hint = el('p');
    hint.textContent = knockoutHint(state.knockout);
    box.appendChild(hint);
  }

  function knockoutHint(keys) {
    var has = function (k) { return keys.indexOf(k) >= 0; };
    if (has('G6Pase')) {
      return 'G6Pase blocked → the liver can no longer hydrolyse G6P to free glucose for ' +
        'release into the blood, so hepatic glucose output collapses. G6P is diverted to ' +
        'glycogen synthesis and the PPP (represented by boundary outlets in the model); ' +
        'clinically this corresponds to glycogen storage disease type I (von Gierke).';
    }
    if (has('PC') || has('PEPCK')) {
      return 'PC or PEPCK blocked → pyruvate cannot enter gluconeogenesis (this is the first ' +
        'bypass), so the gluconeogenic half of hepatic glucose output disappears and only ' +
        'glycogenolysis remains. Lactate and alanine can no longer be recycled into glucose.';
    }
    if (has('FBPase1')) {
      return 'FBPase-1 blocked → gluconeogenesis is cut at F1,6BP → F6P and F1,6BP accumulates. ' +
        'This is the third bypass; the liver can still release glucose from glycogen breakdown, ' +
        'but the gluconeogenic contribution is lost.';
    }
    if (has('PFK1') || has('PK')) {
      return 'PFK-1 or PK blocked → the main glycolytic flux is obstructed. The fasting liver ' +
        'already runs mainly on gluconeogenesis, so the effect on hepatic glucose output is ' +
        'limited; the visible signature is accumulation of upstream intermediates (F6P / PEP).';
    }
    if (has('GK')) {
      return 'GK blocked → the liver no longer takes up glucose according to blood glucose ' +
        '(it loses its glucose-sensor function), and net output equals the G6Pase flux. ' +
        'After a glucose load the liver can no longer clear blood glucose effectively.';
    }
    return 'With this step blocked the model re-solves the steady state: upstream pools ' +
      'accumulate, downstream pools fall, and some intermediates are diverted through ' +
      'boundary bypasses (glycogen, PPP, lactate) until a new steady state is reached.';
  }

  /* ==========================================================================
   * 9. Drug panel
   * ======================================================================== */
  function findDrug(id) {
    var list = M.DRUGS || DEFAULT_DRUGS;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }

  /* Drug table (kept in sync with model.js; IC₅₀ sources in the docs workbook) */
  var DEFAULT_DRUGS = [
    { id: 'DG', name: '2-Deoxy-D-glucose', target: 'GK', mech: 'competitive',
      ic50_uM: 400, note: 'Glucose analogue; GK phosphorylates it but it cannot be metabolized further' },
    { id: 'MPA', name: '3-Mercaptopicolinic acid', target: 'PEPCK', mech: 'noncompetitive',
      ic50_uM: 65, note: 'PEPCK inhibitor (IC₅₀ ≈ 65 µM)' },
    { id: 'G6PT', name: 'S4048 (G6PT inhibitor)', target: 'G6Pase', mech: 'noncompetitive',
      ic50_uM: 5, note: 'Inhibits the ER-membrane G6P transporter G6PT (SLC37A4), indirectly blocking the G6Pase system' },
    { id: 'MB05032', name: 'MB05032 (active form of CS-917)', target: 'FBPase1', mech: 'noncompetitive',
      ic50_uM: 0.016, note: 'Human liver FBPase IC₅₀ = 16 nM' },
    { id: 'ATA', name: 'ATA aurintricarboxylic acid', target: 'PFK1', mech: 'noncompetitive',
      ic50_uM: 10, note: 'Direct PFK-1 inhibitor (3-PO is a PFKFB3 inhibitor and is not listed)' }
  ];

  function renderDrugList() {
    var wrap = $('drug-list');
    wrap.innerHTML = '';
    var list = M.DRUGS || DEFAULT_DRUGS;

    list.forEach(function (d) {
      var on = !!state.drugs.filter(function (x) { return x.id === d.id; }).length;
      var item = el('div', 'drug-item' + (on ? ' is-on' : ''));

      var head = el('label', 'drug-head');
      var cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.checked = on;
      head.appendChild(cb);
      head.appendChild(el('span', 'drug-name', d.name));
      head.appendChild(el('span', 'drug-target', d.target));
      item.appendChild(head);

      var dose = el('div', 'drug-dose');
      var row = el('div', 'drug-dose-row');
      var label = el('span', null, 'Dose/IC₅₀ = 1.0');
      var val = el('span', null, '');
      row.appendChild(label); row.appendChild(val);
      dose.appendChild(row);

      var range = document.createElement('input');
      range.type = 'range';
      range.min = -2; range.max = 2; range.step = 0.05;
      var cur = state.drugs.filter(function (x) { return x.id === d.id; })[0];
      range.value = cur ? Math.log10(cur.conc / d.ic50_uM) : 0;
      dose.appendChild(range);
      item.appendChild(dose);

      function syncDose() {
        var ratio = Math.pow(10, parseFloat(range.value));
        var conc = ratio * d.ic50_uM;
        label.textContent = 'Dose/IC₅₀ = ' + (ratio < 0.1 ? ratio.toFixed(2) : ratio.toFixed(1));
        val.textContent = fmtConc(conc);
        setDrug(d.id, conc);
      }
      range.addEventListener('input', syncDose);

      cb.addEventListener('change', function () {
        if (cb.checked) {
          item.classList.add('is-on');
          range.value = 0;
          syncDose();
        } else {
          item.classList.remove('is-on');
          removeDrug(d.id);
        }
      });
      wrap.appendChild(item);
    });
  }

  function fmtConc(uM) {
    if (uM >= 1000) return (uM / 1000).toFixed(1) + ' mM';
    if (uM >= 1) return uM.toFixed(1) + ' µM';
    return (uM * 1000).toFixed(0) + ' nM';
  }

  function setDrug(id, conc) {
    var found = false;
    for (var i = 0; i < state.drugs.length; i++) {
      if (state.drugs[i].id === id) { state.drugs[i].conc = conc; found = true; }
    }
    if (!found) state.drugs.push({ id: id, conc: conc });
    recompute();
    refreshAll();
  }

  function removeDrug(id) {
    state.drugs = state.drugs.filter(function (d) { return d.id !== id; });
    recompute();
    refreshAll();
  }

  /* ==========================================================================
   * 10. Glucose–flux curve
   * ======================================================================== */
  function renderChart() {
    var box = $('mini-chart');
    if (!state.chartShown) { box.hidden = true; return; }
    box.hidden = false;

    var canvas = $('chart-canvas');
    var ctx = canvas.getContext('2d');
    var W = canvas.width, H = canvas.height;
    ctx.clearRect(0, 0, W, H);

    var pts = [], glcs = [];
    var mod = buildMod();
    for (var g = 3; g <= 12.0001; g += 0.25) {
      var s = M.solve(g, mod);
      glcs.push(g);
      pts.push({ hgo: s.net.HGO });
    }

    var padL = 46, padR = 12, padT = 14, padB = 28;
    var plotW = W - padL - padR, plotH = H - padT - padB;
    var yMin = 0, yMax = 0;
    pts.forEach(function (p) {
      yMin = Math.min(yMin, p.hgo); yMax = Math.max(yMax, p.hgo);
    });
    yMax = Math.max(yMax, 0.7) * 1.1;
    yMin = Math.min(yMin, -0.1);
    var yOf = function (v) { return padT + plotH * (1 - (v - yMin) / (yMax - yMin)); };
    var xOf = function (g) { return padL + plotW * (g - 3) / 9; };

    ctx.strokeStyle = '#e8e8e8'; ctx.lineWidth = 1;
    ctx.font = '10px sans-serif'; ctx.fillStyle = '#6b6b6b';
    for (var yv = 0; yv <= yMax; yv += 0.2) {
      var yy = yOf(yv);
      ctx.beginPath(); ctx.moveTo(padL, yy); ctx.lineTo(W - padR, yy); ctx.stroke();
      ctx.fillText(yv.toFixed(1), 6, yy + 3);
    }
    for (var xv = 3; xv <= 12; xv += 1) {
      var xx = xOf(xv);
      ctx.beginPath(); ctx.moveTo(xx, padT); ctx.lineTo(xx, H - padB); ctx.stroke();
      ctx.fillText(xv.toFixed(0), xx - 4, H - padB + 12);
    }
    ctx.strokeStyle = '#999'; ctx.beginPath();
    ctx.moveTo(padL, yOf(0)); ctx.lineTo(W - padR, yOf(0)); ctx.stroke();

    ctx.strokeStyle = '#b4622a'; ctx.lineWidth = 2; ctx.beginPath();
    pts.forEach(function (p, i) {
      var x = xOf(glcs[i]), y = yOf(p.hgo);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();

    ctx.fillStyle = '#1f5f8b';
    ctx.beginPath();
    ctx.arc(xOf(state.glc), yOf(state.sol.net.HGO), 3.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#444'; ctx.font = '10px sans-serif';
    ctx.fillText('Net hepatic glucose output (µmol/min/g)', padL + 2, padT + 9);
    ctx.fillText('Blood glucose (mM)', W - padR - 84, H - 4);
    ctx.fillText('← gluconeogenesis dominates', padL + 4, yOf(0) - 5);

    $('chart-note').textContent =
      'Higher blood glucose → greater GK uptake and higher F-2,6-BP → stronger glycolysis ' +
      'and suppressed gluconeogenesis, so net hepatic glucose output falls. ' +
      'The curve is the steady-state solution under the current intervention.';
  }

  /* ==========================================================================
   * 11. Global refresh
   * ======================================================================== */
  function refreshAll() {
    renderStatus();
    renderEnergy();
    renderInfo();
    if (D && D.updateFlux) D.updateFlux($('map'), state.sol, state.selected);
  }

  function renderMap() {
    if (!D || !D.render) return;
    D.render($('map'), {
      glc: state.glc,
      sol: state.sol,
      selected: state.selected,
      content: C
    });
    if (state.selected && D.highlight) D.highlight($('map'), state.selected.kind, state.selected.id);
  }

  /* ==========================================================================
   * 12. Event wiring
   * ======================================================================== */
  function bind() {
    var gr = $('glc-range');
    gr.addEventListener('input', function () {
      state.glc = parseFloat(gr.value);
      $('glc-value').textContent = state.glc.toFixed(1) + ' mM';
      recompute();
      refreshAll();
      if (state.chartShown) renderChart();
    });

    $('btn-sweep').addEventListener('click', function () {
      state.chartShown = !state.chartShown;
      $('btn-sweep').classList.toggle('is-on', state.chartShown);
      renderChart();
      if (state.chartShown) {
        $('mini-chart').scrollIntoView({ block: 'nearest', behavior: 'smooth' });
      }
    });

    $('btn-reset-all').addEventListener('click', function () {
      state.glc = 5.0;
      state.knockout = [];
      state.drugs = [];
      state.chartShown = false;
      $('glc-range').value = 5.0;
      $('glc-value').textContent = '5.0 mM';
      $('btn-sweep').classList.remove('is-on');
      $('mini-chart').hidden = true;
      $('ko-result').hidden = true;
      recompute();
      renderKnockoutList();
      renderDrugList();
      refreshAll();
    });

    $('btn-reset-view').addEventListener('click', function () {
      if (D && D.fit) D.fit($('map'));
    });

    $('btn-export-svg').addEventListener('click', function () {
      var svg = $('map');
      var clone = svg.cloneNode(true);
      clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      var src = new XMLSerializer().serializeToString(clone);
      var blob = new Blob([src], { type: 'image/svg+xml;charset=utf-8' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'hepatic_glycolysis_gluconeogenesis.svg';
      document.body.appendChild(a); a.click(); document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    });

    var tabs = document.querySelectorAll('.tab');
    for (var i = 0; i < tabs.length; i++) {
      (function (t) {
        t.addEventListener('click', function () { onTabClick(t.getAttribute('data-tab')); });
      })(tabs[i]);
    }

    $('map').addEventListener('click', onMapClick);

    var si = $('search-input');
    si.addEventListener('input', function () { doSearch(si.value); });
    si.addEventListener('focus', function () { if (si.value) doSearch(si.value); });
    si.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { $('search-results').hidden = true; si.blur(); }
    });
    document.addEventListener('click', function (e) {
      if (!e.target.closest || !e.target.closest('.search-box')) {
        $('search-results').hidden = true;
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        state.selected = null;
        renderInfo();
        if (D && D.highlight) D.highlight($('map'), null, null);
      }
    });
  }

  /* ==========================================================================
   * 13. Boot
   * ======================================================================== */
  function init() {
    if (C.meta) {
      $('disclaimer').textContent = C.meta.disclaimer ||
        'Teaching model, rough quantitative; not for clinical prediction.';
    } else {
      $('disclaimer').textContent = 'Teaching model, rough quantitative; not for clinical prediction.';
    }
    $('footer-right').textContent =
      'Reference state: adult fasted · blood glucose 5.0 mM · hepatic glucose output 0.50 µmol/min/g';

    recompute();
    renderMap();
    renderKnockoutList();
    renderDrugList();
    refreshAll();
    bind();

    // Show one pathway entry by default so the panel is not blank
    select('pathways', 'PW-GLY', false);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
