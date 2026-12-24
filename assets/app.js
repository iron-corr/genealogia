(() => {
  'use strict';

  const DATA = window.FAMILY_DATA;
  if (!DATA) return;

  const peopleById = Object.fromEntries(DATA.people.map(p => [p.id, p]));
  const sourcesById = Object.fromEntries(DATA.sources.map(s => [s.id, s]));
  const artifactsById = Object.fromEntries(DATA.artifacts.map(a => [a.id, a]));
  const placesById = Object.fromEntries(DATA.places.map(p => [p.id, p]));

  const EVENT_LABELS = {
    BIRT: 'Nascimento',
    BAPM: 'Batismo',
    MARR: 'Casamento',
    DEAT: 'Óbito',
    BURI: 'Sepultamento',
    IMMI: 'Imigração',
    RESI: 'Residência',
    OCCU: 'Ocupação',
    EVEN: 'Registro',
  };

  // 4 Archival Quadrant Palettes (matches Tyler Beauchamp's muted pastel harmony)
  const QUAD_PALETTES = [
    { name: 'Corradi & Corlaiti', inner: [215, 203, 184], outer: [236, 229, 217], dot: '#b9a68a' },
    { name: 'Nogueira, Faria & Cabral', inner: [197, 220, 196], outer: [227, 238, 225], dot: '#8db58c' },
    { name: 'Fortes Bustamante & Fuertes', inner: [194, 212, 229], outer: [225, 234, 243], dot: '#87a8c5' },
    { name: 'Oliveira Vilela & Caldeira Brant', inner: [222, 196, 194], outer: [240, 226, 224], dot: '#c29693' },
  ];

  const COUNTRY_FLAGS = {
    BR: { emoji: '🇧🇷', label: 'Brasil' },
    PT: { emoji: '🇵🇹', label: 'Portugal' },
    ES: { emoji: '🇪🇸', label: 'Espanha' },
    IT: { emoji: '🇮🇹', label: 'Itália' },
    AT_IMP: { emoji: '🇦🇹', label: 'Imp. Austríaco' },
    AT_IT: { emoji: '🇦🇹🇮🇹', label: 'Imp. Austríaco / Itália' },
    BE: { emoji: '🇧🇪', label: 'Bélgica (Flandres)' },
  };

  // =========================================================================
  // GLOBAL APPLICATION STATE
  // =========================================================================
  const state = {
    view: 'tree',            // tree | artifacts | timeline | places | summary
    rootId: 'COUPLE',        // COUPLE | I001 | I002 | I181 | I011 | any person id
    maxDepth: 23,            // 5 | 9 | 15 | 23
    chartMode: 'fan',        // fan | pedigree
    selectedPersonId: null,
    personSubTab: 'story',   // story | family | sources | media
    hoveredWedge: null,
    artMode: 'gallery',      // gallery | table
    artScale: 1.0,
    tlMode: 'stories',       // stories | events
    tlScale: 1.0,
    tlQuery: '',
    eraFilter: 'all',
    selectedPlaceId: null,
    lbIndex: 0,
    lbZoom: 1,
    lbShowParsed: false,
    lbInfoOpen: true,
  };

  // Utilities
  const esc = s => String(s ?? '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
  const initials = name => {
    const parts = String(name || '').replace(/\(.*?\)/g, '').trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return '?';
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  };
  const lifespan = p => {
    if (!p) return '';
    const b = p.birth_year ? String(p.birth_year) : '';
    const d = p.death_year ? String(p.death_year) : '';
    if (b && d) return `${b}–${d}`;
    if (b) return `*${b}`;
    if (d) return `†${d}`;
    return '';
  };
  const shortName = name => {
    const parts = String(name || '').replace(/["“”]/g, '').trim().split(/\s+/);
    if (parts.length <= 2) return parts.join(' ');
    return `${parts[0]} ${parts[parts.length - 1]}`;
  };
  const genLabel = gen => {
    const g = Math.abs(gen || 0);
    if (g === 0) return 'Geração 0 (Âncora)';
    if (g === 1) return 'Pais · Gen −1';
    if (g === 2) return 'Avós · Gen −2';
    if (g === 3) return 'Bisavós · Gen −3';
    if (g === 4) return 'Trisavós · Gen −4';
    if (g === 5) return 'Tetravós · Gen −5';
    return `${g - 1}º avô/avó · Gen −${g}`;
  };
  const flagBadge = p => {
    const codes = (p.countries && p.countries.length) ? p.countries : [p.country || 'BR'];
    return codes.map(c => {
      const f = COUNTRY_FLAGS[c] || COUNTRY_FLAGS.BR;
      return `<span title="${esc(f.label)}">${f.emoji}</span>`;
    }).join(' ');
  };

  // =========================================================================
  // POPOVERS & VIEW SWITCHING
  // =========================================================================
  const allPopovers = [...document.querySelectorAll('.popover')];
  function closeAllPopovers() {
    allPopovers.forEach(p => p.classList.add('hidden'));
    const btn = document.getElementById('treeMenuBtn');
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }
  function bindPopover(btnId, popId) {
    const btn = document.getElementById(btnId);
    const pop = document.getElementById(popId);
    if (!btn || !pop) return;
    btn.addEventListener('click', e => {
      e.stopPropagation();
      const wasHidden = pop.classList.contains('hidden');
      closeAllPopovers();
      if (wasHidden) {
        pop.classList.remove('hidden');
        btn.setAttribute('aria-expanded', 'true');
      }
    });
  }
  bindPopover('treeMenuBtn', 'treeMenuPopover');
  bindPopover('depthPillBtn', 'depthPopover');
  bindPopover('chartTypeBtn', 'chartTypePopover');
  bindPopover('eraPillBtn', 'eraPopover');
  bindPopover('downloadsBtn', 'downloadsPopover');
  document.addEventListener('click', e => {
    if (!e.target.closest('.popover-anchor')) closeAllPopovers();
  });

  function switchView(v) {
    state.view = v;
    document.querySelectorAll('#mainNavTabs .seg-btn').forEach(b => {
      const act = b.dataset.view === v;
      b.classList.toggle('active', act);
      b.setAttribute('aria-selected', String(act));
    });
    document.querySelectorAll('.view').forEach(sec => sec.classList.toggle('active', sec.id === `view-${v}`));
    document.querySelectorAll('.ctrl-group').forEach(g => g.classList.toggle('hidden', g.id !== `ctrl-${v}`));

    document.getElementById('artifactsSubTabs').classList.toggle('hidden', v !== 'artifacts');
    document.getElementById('timelineSubTabs').classList.toggle('hidden', v !== 'timeline');
    document.querySelector('.subtle-credit').classList.toggle('hidden', v !== 'tree');

    if (v !== 'places') closePlaceDrawer();
    if (v === 'tree') {
      requestAnimationFrame(() => { resizeFan(); drawFan(); });
    } else if (v === 'artifacts') {
      renderArtifacts();
    } else if (v === 'timeline') {
      renderTimeline();
    } else if (v === 'places') {
      initOrRefreshMap();
    } else if (v === 'summary') {
      renderSummary();
    }
  }

  document.getElementById('mainNavTabs').addEventListener('click', e => {
    const b = e.target.closest('[data-view]');
    if (b) switchView(b.dataset.view);
  });

  // =========================================================================
  // VIEW 1: ADAPTIVE RADIAL FAN CHART (22 GENERATIONS)
  // =========================================================================
  const fanCanvas = document.getElementById('fanCanvas');
  const fanCtx = fanCanvas.getContext('2d');
  const fanTooltip = document.getElementById('fanTooltip');
  const FAN_START = Math.PI * 0.86;   // ~155° (lower-left)
  const FAN_END = Math.PI * 2.14;     // ~385° (lower-right), 230° upward arch
  const HUB_R = 46;

  let W = 1200, H = 760, DPR = 1;
  let cam = { x: 600, y: 520, k: 0.6 };
  let camTarget = null;
  let wedges = [];
  let wedgesByPerson = {};
  let maxRingRendered = 1;
  const portraitImgs = {};

  // Preload verified portraits
  DATA.people.forEach(p => {
    if (p.portrait) {
      const img = new Image();
      img.src = p.portrait;
      img.onload = () => { portraitImgs[p.id] = img; if (state.view === 'tree') drawFan(); };
    }
  });

  function ringBounds(ring) {
    // Progressive archival ring thicknesses
    let r = HUB_R + 4;
    for (let i = 1; i < ring; i++) {
      r += i <= 2 ? 54 : i <= 5 ? 48 : i <= 11 ? 42 : 36;
    }
    const h = ring <= 2 ? 54 : ring <= 5 ? 48 : ring <= 11 ? 42 : 36;
    return [r, r + h];
  }

  function buildAncestorTree(rootId, maxDepth) {
    function buildNode(pid, ring, quadHint) {
      const p = peopleById[pid];
      if (!p) return null;
      const node = { pid, p, ring, quad: quadHint, left: null, right: null, weight: 1 };
      if (ring < maxDepth && p.parents && p.parents.length) {
        const fatherId = p.parents[0] || null;
        const motherId = p.parents[1] || null;
        if (fatherId && peopleById[fatherId]) {
          const q = ring === 1 ? (quadHint === 0 ? 0 : 2) : quadHint;
          node.left = buildNode(fatherId, ring + 1, q);
        }
        if (motherId && peopleById[motherId]) {
          const q = ring === 1 ? (quadHint === 0 ? 1 : 3) : quadHint;
          node.right = buildNode(motherId, ring + 1, q);
        }
        if (node.left && node.right) {
          node.weight = node.left.weight + node.right.weight;
        } else if (node.left) {
          node.weight = node.left.weight + 0.28;
        } else if (node.right) {
          node.weight = node.right.weight + 0.28;
        }
      }
      return node;
    }

    if (rootId === 'COUPLE') {
      const left = buildNode('I001', 1, 0);
      const right = buildNode('I002', 1, 2);
      return { virtual: true, label: 'Corradi & Bustamante', left, right, weight: (left?.weight || 1) + (right?.weight || 1) };
    }
    const p = peopleById[rootId] || peopleById.I001;
    const fatherId = p.parents?.[0];
    const motherId = p.parents?.[1];
    const left = fatherId ? buildNode(fatherId, 1, 0) : null;
    const right = motherId ? buildNode(motherId, 1, 2) : null;
    return { virtual: false, pid: p.id, p, label: p.name, left, right, weight: (left?.weight || 0.5) + (right?.weight || 0.5) };
  }

  function layoutFan() {
    wedges = [];
    wedgesByPerson = {};
    maxRingRendered = 1;
    const tree = buildAncestorTree(state.rootId, state.maxDepth);

    function assign(node, a0, a1, pathIds) {
      if (!node) return;
      if (node.ring > maxRingRendered) maxRingRendered = node.ring;
      const [r0, r1] = ringBounds(node.ring);
      const nextPath = [...pathIds, node.pid];
      const w = {
        pid: node.pid,
        p: node.p,
        ring: node.ring,
        quad: node.quad,
        a0, a1, r0, r1,
        midA: (a0 + a1) / 2,
        midR: (r0 + r1) / 2,
        path: nextPath,
      };
      wedges.push(w);
      (wedgesByPerson[node.pid] ||= []).push(w);

      if (!node.left && !node.right) return;
      // Adaptive damped weighting keeps shallow branches balanced & outer spires readable
      const exp = node.ring <= 2 ? 0.62 : 0.86;
      const wl = node.left ? Math.pow(node.left.weight, exp) : 0.24;
      const wr = node.right ? Math.pow(node.right.weight, exp) : 0.24;
      const tot = wl + wr;
      const split = a0 + (a1 - a0) * (wl / tot);
      if (node.left) assign(node.left, a0, split, nextPath);
      if (node.right) assign(node.right, split, a1, nextPath);
    }

    // Split root across the 230° fan with gentle balance between paternal & maternal halves
    const wl = tree.left ? Math.pow(tree.left.weight, 0.52) : 1;
    const wr = tree.right ? Math.pow(tree.right.weight, 0.52) : 1;
    const split = FAN_START + (FAN_END - FAN_START) * (wl / (wl + wr));
    if (tree.left) assign(tree.left, FAN_START, split, []);
    if (tree.right) assign(tree.right, split, FAN_END, []);
    state.fanHub = tree;
  }

  function wedgeColor(w, isHovered, isSelected, isOnPath) {
    const pal = QUAD_PALETTES[w.quad] || QUAD_PALETTES[0];
    // Ring 1 blends gently; outer rings lighten gracefully like archival paper
    const t = Math.min(1, Math.max(0, (w.ring - 1) / Math.max(8, maxRingRendered)));
    let r = pal.inner[0] + (pal.outer[0] - pal.inner[0]) * t;
    let g = pal.inner[1] + (pal.outer[1] - pal.inner[1]) * t;
    let b = pal.inner[2] + (pal.outer[2] - pal.inner[2]) * t;
    if (isSelected || isHovered) {
      r -= 20; g -= 20; b -= 20;
    } else if (isOnPath) {
      r -= 10; g -= 10; b -= 10;
    }
    return `rgb(${Math.round(r)}, ${Math.round(g)}, ${Math.round(b)})`;
  }

  function fitFan(smooth = true) {
    const outerR = ringBounds(maxRingRendered)[1] + 24;
    // Fan extends from y = -outerR (top) to y = +outerR*sin(25°) + 60 (bottom)
    const spanX = outerR * 2.04;
    const spanY = outerR * 1.44;
    const padX = W < 640 ? 18 : 64;
    const padY = W < 640 ? 96 : 86;
    const k = Math.min(1.35, Math.max(0.24, Math.min((W - padX * 2) / spanX, (H - padY * 2) / spanY)));
    const target = {
      x: W / 2,
      y: H * (W < 640 ? 0.66 : 0.72),
      k,
    };
    if (smooth) {
      camTarget = target;
      startAnimLoop();
    } else {
      cam = target;
      camTarget = null;
      updateZoomReadout();
      drawFan();
    }
  }

  function updateZoomReadout() {
    const pct = Math.round(cam.k * 100);
    document.getElementById('treeZoomPct').textContent = `${pct}%`;
  }

  let animRunning = false;
  function startAnimLoop() {
    if (animRunning) return;
    animRunning = true;
    const tick = () => {
      if (!camTarget) { animRunning = false; return; }
      cam.x += (camTarget.x - cam.x) * 0.16;
      cam.y += (camTarget.y - cam.y) * 0.16;
      cam.k += (camTarget.k - cam.k) * 0.16;
      updateZoomReadout();
      drawFan();
      if (Math.abs(camTarget.x - cam.x) < 0.5 && Math.abs(camTarget.y - cam.y) < 0.5 && Math.abs(camTarget.k - cam.k) < 0.002) {
        cam = { ...camTarget };
        camTarget = null;
        updateZoomReadout();
        drawFan();
        animRunning = false;
      } else {
        requestAnimationFrame(tick);
      }
    };
    requestAnimationFrame(tick);
  }

  function resizeFan() {
    const r = fanCanvas.getBoundingClientRect();
    W = Math.max(300, r.width);
    H = Math.max(300, r.height);
    DPR = Math.min(window.devicePixelRatio || 1, 2);
    fanCanvas.width = Math.floor(W * DPR);
    fanCanvas.height = Math.floor(H * DPR);
    fanCtx.setTransform(DPR, 0, 0, DPR, 0, 0);
  }

  function drawFan() {
    if (state.view !== 'tree' || state.chartMode !== 'fan') return;
    const ctx = fanCtx;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#f6f4ef';
    ctx.fillRect(0, 0, W, H);

    ctx.save();
    ctx.translate(cam.x, cam.y);
    ctx.scale(cam.k, cam.k);

    const activePath = new Set(state.hoveredWedge?.path || []);
    const selId = state.selectedPersonId;

    // 1. Draw all ancestor wedges
    for (let i = 0; i < wedges.length; i++) {
      const w = wedges[i];
      const isHov = state.hoveredWedge === w;
      const isSel = selId && w.pid === selId;
      const onPath = activePath.has(w.pid);

      ctx.beginPath();
      ctx.arc(0, 0, w.r1, w.a0, w.a1);
      ctx.arc(0, 0, w.r0, w.a1, w.a0, true);
      ctx.closePath();

      ctx.fillStyle = wedgeColor(w, isHov, isSel, onPath);
      ctx.fill();
      ctx.lineWidth = (isSel ? 1.8 : 0.85) / Math.max(0.45, Math.sqrt(cam.k));
      ctx.strokeStyle = isSel ? '#181818' : isHov ? 'rgba(24,24,24,0.45)' : '#f6f4ef';
      ctx.stroke();
    }

    // 2. Draw crisp adaptive typography inside wedges
    ctx.textBaseline = 'middle';
    for (let i = 0; i < wedges.length; i++) {
      const w = wedges[i];
      const arcScreenPx = (w.a1 - w.a0) * w.midR * cam.k;
      const radialScreenPx = (w.r1 - w.r0) * cam.k;

      // Tangential labels for inner rings (1–3) when wide enough
      if (w.ring <= 3 && arcScreenPx >= 42) {
        ctx.save();
        ctx.rotate(w.midA + Math.PI / 2);
        const flip = Math.sin(w.midA) > 0.25;
        if (flip) ctx.rotate(Math.PI);
        const yPos = flip ? w.midR : -w.midR;
        const maxTxtW = (w.a1 - w.a0) * w.midR * 0.84;
        const fs = w.ring === 1 ? 12 : w.ring === 2 ? 10.5 : 9;
        ctx.font = `500 ${fs}px Inter, -apple-system, sans-serif`;
        ctx.fillStyle = '#201e1b';
        ctx.textAlign = 'center';
        const label = trimText(ctx, shortName(w.p.name), maxTxtW);
        const life = lifespan(w.p);
        ctx.fillText(label, 0, life ? yPos - fs * 0.55 : yPos);
        if (life && radialScreenPx >= 24) {
          ctx.font = `400 ${Math.max(7.5, fs - 2)}px Inter, -apple-system, sans-serif`;
          ctx.fillStyle = 'rgba(32,30,27,0.62)';
          ctx.fillText(life, 0, yPos + fs * 0.6);
        }
        ctx.restore();
      } else if (arcScreenPx >= 11 && radialScreenPx >= 24 && (w.r1 - w.r0) * cam.k >= 26) {
        // Radial outward text (fades in smoothly when zoomed in, keeping overview clean)
        ctx.save();
        const onLeft = Math.cos(w.midA) < 0;
        ctx.rotate(onLeft ? w.midA + Math.PI : w.midA);
        const maxTxtW = (w.r1 - w.r0) - 8;
        const fs = Math.min(9.5, Math.max(6.4, (w.a1 - w.a0) * w.midR * 0.52));
        ctx.font = `500 ${fs}px Inter, -apple-system, sans-serif`;
        ctx.fillStyle = '#23211d';
        ctx.textAlign = onLeft ? 'right' : 'left';
        const xPos = onLeft ? -(w.r0 + 4) : (w.r0 + 4);
        const txt = trimText(ctx, shortName(w.p.name), maxTxtW);
        if (txt && txt.length >= 4) ctx.fillText(txt, xPos, 0);
        ctx.restore();
      }
    }

    // 3. Draw center hub medallion
    ctx.save();
    ctx.shadowColor = 'rgba(24,24,24,0.10)';
    ctx.shadowBlur = 16;
    ctx.shadowOffsetY = 3;
    ctx.beginPath();
    ctx.arc(0, 0, HUB_R, 0, Math.PI * 2);
    ctx.fillStyle = '#ffffff';
    ctx.fill();
    ctx.shadowColor = 'transparent';
    ctx.lineWidth = 1.2;
    ctx.strokeStyle = 'rgba(24,24,24,0.12)';
    ctx.stroke();

    const hub = state.fanHub;
    if (hub && !hub.virtual && portraitImgs[hub.pid]) {
      ctx.save();
      ctx.beginPath();
      ctx.arc(0, 0, HUB_R - 4, 0, Math.PI * 2);
      ctx.clip();
      const im = portraitImgs[hub.pid];
      const sc = Math.max((HUB_R * 2) / im.width, (HUB_R * 2) / im.height);
      ctx.drawImage(im, -im.width * sc / 2, -im.height * sc / 2, im.width * sc, im.height * sc);
      ctx.restore();
    } else {
      ctx.fillStyle = '#181818';
      ctx.font = '500 19px Newsreader, Georgia, serif';
      ctx.textAlign = 'center';
      ctx.fillText(hub?.virtual ? 'C · B' : initials(hub?.label), 0, -4);
      ctx.fillStyle = '#6b665d';
      ctx.font = '500 8.5px Inter, sans-serif';
      ctx.fillText(hub?.virtual ? '1364–2026' : (lifespan(hub?.p) || 'Raiz'), 0, 14);
    }

    // Hub caption below circle
    const shownGens = hub?.virtual ? Math.max(1, maxRingRendered - 1) : maxRingRendered;
    ctx.fillStyle = '#181818';
    ctx.font = '500 12px Newsreader, Georgia, serif';
    ctx.textAlign = 'center';
    ctx.fillText(hub?.label || 'Corradi & Bustamante', 0, HUB_R + 17);
    ctx.fillStyle = '#8c867b';
    ctx.font = '400 9.5px Inter, sans-serif';
    ctx.fillText(`${DATA.meta.individuals_count} ancestrais · ${shownGens} gerações`, 0, HUB_R + 31);
    ctx.restore();

    ctx.restore();
  }

  function trimText(ctx, text, maxW) {
    if (maxW < 14) return '';
    if (ctx.measureText(text).width <= maxW) return text;
    let s = text;
    while (s.length > 2 && ctx.measureText(s + '…').width > maxW) s = s.slice(0, -1);
    return s.length > 2 ? s + '…' : '';
  }

  function screenToWorld(sx, sy) {
    return { x: (sx - cam.x) / cam.k, y: (sy - cam.y) / cam.k };
  }

  function hitWedgeAt(sx, sy) {
    const w = screenToWorld(sx, sy);
    const dist = Math.hypot(w.x, w.y);
    if (dist <= HUB_R) return null;
    let ang = Math.atan2(w.y, w.x);
    if (ang < 0) ang += Math.PI * 2;
    // Normalize into [FAN_START, FAN_END]
    if (ang < FAN_START - 0.1) ang += Math.PI * 2;
    for (let i = wedges.length - 1; i >= 0; i--) {
      const wg = wedges[i];
      if (dist >= wg.r0 && dist <= wg.r1 && ang >= wg.a0 && ang <= wg.a1) return wg;
    }
    return null;
  }

  // Fan pointer, drag, wheel & 2-finger pinch-to-zoom
  const activePointers = new Map();
  let isPanning = false, moved = false, panStart = { x: 0, y: 0 }, downPos = { x: 0, y: 0 }, pinch = null;

  function getPinch() {
    const rc = fanCanvas.getBoundingClientRect();
    const [a, b] = [...activePointers.values()];
    return {
      d: Math.hypot(a.x - b.x, a.y - b.y),
      mx: (a.x + b.x) / 2 - rc.left,
      my: (a.y + b.y) / 2 - rc.top,
    };
  }

  fanCanvas.addEventListener('pointerdown', e => {
    activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (activePointers.size === 2) {
      isPanning = false; moved = true; camTarget = null;
      const m = getPinch();
      pinch = { d0: Math.max(10, m.d), k0: cam.k, w: screenToWorld(m.mx, m.my) };
      fanCanvas.setPointerCapture(e.pointerId);
      return;
    }
    const rc = fanCanvas.getBoundingClientRect();
    const sx = e.clientX - rc.left, sy = e.clientY - rc.top;
    downPos = { x: sx, y: sy };
    panStart = { x: sx - cam.x, y: sy - cam.y };
    isPanning = true;
    moved = false;
    camTarget = null;
    fanCanvas.setPointerCapture(e.pointerId);
  });

  fanCanvas.addEventListener('pointermove', e => {
    if (activePointers.has(e.pointerId)) activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch && activePointers.size >= 2) {
      const m = getPinch();
      cam.k = Math.min(3.5, Math.max(0.2, pinch.k0 * (m.d / pinch.d0)));
      cam.x = m.mx - pinch.w.x * cam.k;
      cam.y = m.my - pinch.w.y * cam.k;
      updateZoomReadout();
      drawFan();
      return;
    }
    const rc = fanCanvas.getBoundingClientRect();
    const sx = e.clientX - rc.left, sy = e.clientY - rc.top;
    if (isPanning) {
      if (Math.hypot(sx - downPos.x, sy - downPos.y) > 4) moved = true;
      cam.x = sx - panStart.x;
      cam.y = sy - panStart.y;
      fanTooltip.classList.add('hidden');
      drawFan();
      return;
    }
    const hit = hitWedgeAt(sx, sy);
    if (hit !== state.hoveredWedge) {
      state.hoveredWedge = hit;
      fanCanvas.style.cursor = hit ? 'pointer' : 'grab';
      drawFan();
    }
    if (hit) {
      const life = lifespan(hit.p);
      fanTooltip.innerHTML = `${esc(hit.p.name)}${life ? `<span>${esc(life)} · ${esc(genLabel(hit.p.gen))}</span>` : ''}`;
      fanTooltip.style.left = `${e.clientX}px`;
      fanTooltip.style.top = `${e.clientY}px`;
      fanTooltip.classList.remove('hidden');
    } else {
      fanTooltip.classList.add('hidden');
    }
  });

  function endFanPointer(e) {
    activePointers.delete(e.pointerId);
    if (activePointers.size < 2) pinch = null;
  }
  fanCanvas.addEventListener('pointercancel', e => { endFanPointer(e); isPanning = false; });
  fanCanvas.addEventListener('pointerleave', () => {
    if (!isPanning) {
      state.hoveredWedge = null;
      fanTooltip.classList.add('hidden');
      drawFan();
    }
  });
  fanCanvas.addEventListener('pointerup', e => {
    const wasPinch = !!pinch || activePointers.size > 1;
    endFanPointer(e);
    isPanning = false;
    if (wasPinch || moved) return;
    const rc = fanCanvas.getBoundingClientRect();
    const hit = hitWedgeAt(e.clientX - rc.left, e.clientY - rc.top);
    if (hit) openPersonDrawer(hit.pid);
  });

  fanCanvas.addEventListener('wheel', e => {
    e.preventDefault();
    camTarget = null;
    const rc = fanCanvas.getBoundingClientRect();
    const sx = e.clientX - rc.left, sy = e.clientY - rc.top;
    const before = screenToWorld(sx, sy);
    cam.k = Math.min(3.5, Math.max(0.2, cam.k * (e.deltaY < 0 ? 1.14 : 0.88)));
    cam.x = sx - before.x * cam.k;
    cam.y = sy - before.y * cam.k;
    updateZoomReadout();
    drawFan();
  }, { passive: false });

  function focusPersonInFan(pid) {
    if (state.view !== 'tree') switchView('tree');
    if (state.chartMode !== 'fan') setChartMode('fan');
    let list = wedgesByPerson[pid];
    if (!list || !list.length) {
      state.rootId = 'COUPLE';
      state.maxDepth = 23;
      document.getElementById('depthLabel').textContent = '22 gerações';
      layoutFan();
      list = wedgesByPerson[pid];
    }
    if (!list || !list.length) return;
    const w = list[0];
    const wx = Math.cos(w.midA) * w.midR;
    const wy = Math.sin(w.midA) * w.midR;
    const k = Math.max(cam.k, w.ring > 8 ? 1.55 : 0.95);
    const offsetX = W >= 900 ? -190 : 0;
    camTarget = { x: W / 2 + offsetX - wx * k, y: H / 2 - wy * k, k };
    startAnimLoop();
  }

  // Classic Pedigree Mode
  function renderPedigree() {
    const wrap = document.getElementById('pedigreeContainer');
    const roots = state.rootId === 'COUPLE' ? ['I001', 'I002'] : [state.rootId];
    function buildBranch(pid, depth, quad) {
      const p = peopleById[pid];
      if (!p || depth > Math.min(state.maxDepth, 8)) return '';
      const pal = QUAD_PALETTES[quad] || QUAD_PALETTES[0];
      const life = lifespan(p);
      let kids = '';
      if (p.parents && p.parents.length && depth < Math.min(state.maxDepth, 8)) {
        const inner = p.parents.map((pr, idx) => {
          const q = depth === 0 ? (quad === 0 ? idx : idx + 2) : quad;
          return buildBranch(pr, depth + 1, q);
        }).join('');
        kids = `<div class="ped-branch">${inner}</div>`;
      }
      return `
        <div>
          <div class="ped-card" data-open-person="${esc(p.id)}">
            <div style="display:flex;align-items:center;gap:10px;min-width:0;">
              <span class="ped-dot" style="background:${pal.dot};"></span>
              <div style="min-width:0;">
                <div style="font-weight:500;">${esc(p.name)}</div>
                <div style="font-size:12px;color:var(--ink-3);">${esc(life || 'Sem datas')} · ${esc(genLabel(p.gen))}</div>
              </div>
            </div>
            <span style="font-size:12px;">${flagBadge(p)}</span>
          </div>
          ${kids}
        </div>`;
    }
    wrap.innerHTML = `<div class="pedigree-inner">${roots.map((r, i) => buildBranch(r, 0, i === 0 ? 0 : 2)).join('')}</div>`;
  }

  function setChartMode(mode) {
    state.chartMode = mode;
    document.getElementById('chartTypeLabel').textContent = mode === 'fan' ? 'Leque' : 'Pedigree';
    document.querySelectorAll('#chartTypePopover [data-chart]').forEach(b => b.classList.toggle('active', b.dataset.chart === mode));
    fanCanvas.classList.toggle('hidden', mode !== 'fan');
    document.getElementById('pedigreeContainer').classList.toggle('hidden', mode === 'fan');
    document.getElementById('treeZoomGroup').classList.toggle('hidden', mode !== 'fan');
    document.getElementById('treeFitBtn').classList.toggle('hidden', mode !== 'fan');
    if (mode === 'pedigree') renderPedigree();
    else { resizeFan(); drawFan(); }
  }

  // Tree controls
  document.getElementById('treeMenuPopover').addEventListener('click', e => {
    const b = e.target.closest('[data-root]');
    if (!b) return;
    state.rootId = b.dataset.root;
    document.querySelectorAll('#treeMenuPopover [data-root]').forEach(el => el.classList.toggle('active', el === b));
    closeAllPopovers();
    layoutFan();
    if (state.view !== 'tree') switchView('tree');
    if (state.chartMode === 'pedigree') renderPedigree();
    else fitFan(true);
  });

  document.getElementById('depthPopover').addEventListener('click', e => {
    const b = e.target.closest('[data-depth]');
    if (!b) return;
    state.maxDepth = Number(b.dataset.depth);
    document.getElementById('depthLabel').textContent = state.maxDepth >= 22 ? '22 gerações' : `${state.maxDepth} gerações`;
    document.querySelectorAll('#depthPopover [data-depth]').forEach(el => el.classList.toggle('active', el === b));
    closeAllPopovers();
    layoutFan();
    if (state.chartMode === 'pedigree') renderPedigree();
    else fitFan(true);
  });

  document.getElementById('chartTypePopover').addEventListener('click', e => {
    const b = e.target.closest('[data-chart]');
    if (!b) return;
    closeAllPopovers();
    setChartMode(b.dataset.chart);
  });

  document.getElementById('treeZoomIn').addEventListener('click', () => {
    camTarget = { x: W / 2 - (W / 2 - cam.x) * 1.28, y: H / 2 - (H / 2 - cam.y) * 1.28, k: Math.min(3.5, cam.k * 1.28) };
    startAnimLoop();
  });
  document.getElementById('treeZoomOut').addEventListener('click', () => {
    camTarget = { x: W / 2 - (W / 2 - cam.x) * 0.78, y: H / 2 - (H / 2 - cam.y) * 0.78, k: Math.max(0.2, cam.k * 0.78) };
    startAnimLoop();
  });
  document.getElementById('treeFitBtn').addEventListener('click', () => fitFan(true));

  // =========================================================================
  // FLOATING PERSON DETAIL DRAWER (CLONE OF JACQUES BEAUCHAMP DRAWER)
  // =========================================================================
  const personDrawer = document.getElementById('personDrawer');
  const personDrawerBody = document.getElementById('personDrawerBody');

  function findLineagePaths(targetId) {
    // BFS upward from Gen 0 (I001 & I002) to targetId
    const paths = [];
    function dfs(curr, path, seen) {
      if (paths.length >= 4) return;
      if (curr === targetId) { paths.push([...path]); return; }
      const p = peopleById[curr];
      if (!p || !p.parents) return;
      for (const par of p.parents) {
        if (!seen.has(par)) {
          seen.add(par);
          path.push(par);
          dfs(par, path, seen);
          path.pop();
          seen.delete(par);
        }
      }
    }
    dfs('I001', ['I001'], new Set(['I001']));
    dfs('I002', ['I002'], new Set(['I002']));
    return paths;
  }

  function openPersonDrawer(pid, subTab = 'story') {
    const p = peopleById[pid];
    if (!p) return;
    closePlaceDrawer();
    state.selectedPersonId = pid;
    state.personSubTab = subTab;
    personDrawer.classList.remove('closed');
    document.getElementById('personDrawerEyebrow').textContent = `${p.id} · ${genLabel(p.gen).toUpperCase()}`;
    renderPersonDrawer();
    if (state.view === 'tree' && state.chartMode === 'fan') drawFan();
  }

  function closePersonDrawer() {
    personDrawer.classList.add('closed');
    state.selectedPersonId = null;
    if (state.view === 'tree' && state.chartMode === 'fan') drawFan();
  }
  document.getElementById('closePersonDrawer').addEventListener('click', closePersonDrawer);

  function renderPersonDrawer() {
    const p = peopleById[state.selectedPersonId];
    if (!p) return;
    const paths = findLineagePaths(p.id);
    const arts = (p.artifacts || []).map(id => artifactsById[id]).filter(Boolean);
    const life = lifespan(p);
    const avatarHtml = p.portrait
      ? `<img src="${esc(p.portrait)}" alt="${esc(p.name)}" />`
      : esc(initials(p.name));

    let tabBody = '';
    if (state.personSubTab === 'story') {
      const pathHtml = paths.length ? `
        <details class="path-accordion">
          <summary>
            <span>${paths.length === 1 ? '1 caminho familiar até a Geração 0' : `${paths.length} caminhos familiares até a Geração 0`}</span>
            <span>⌄</span>
          </summary>
          <div class="path-chain">
            ${paths.map((chain, idx) => `
              <div style="font-size:11px;color:var(--ink-3);margin-top:${idx ? 6 : 0}px;">Caminho ${idx + 1} (${chain.length - 1} gerações):</div>
              ${chain.map(id => `<button class="path-step-btn" data-open-person="${esc(id)}">${esc(peopleById[id]?.name || id)} <span style="color:var(--ink-3);">${esc(lifespan(peopleById[id]))}</span></button>`).join('')}
            `).join('')}
          </div>
        </details>` : '';

      const artStrip = arts.length ? `
        <div class="drawer-section-title">
          <span>Artefatos</span>
          <span class="muted">${arts.length} ${arts.length === 1 ? 'documento' : 'documentos'} →</span>
        </div>
        <div class="thumb-strip">
          ${arts.map(a => `<div class="thumb-card" data-open-artifact="${esc(a.id)}" title="${esc(a.title)}"><img src="${esc(a.image)}" alt="${esc(a.title)}" /></div>`).join('')}
        </div>` : '';

      const eventsHtml = (p.events || []).length ? `
        <div class="drawer-section-title"><span>Eventos de vida</span><span class="muted">${p.events.length}</span></div>
        ${p.events.map(ev => `
          <div class="life-ev-row">
            <div class="life-ev-top">
              <span>${esc(EVENT_LABELS[ev.type] || ev.type)}</span>
              <span style="color:var(--ink-2);font-variant-numeric:tabular-nums;">${esc(ev.date || 's/d')}</span>
            </div>
            ${ev.place ? `<span class="life-ev-place" ${ev.place_id ? `data-jump-place="${esc(ev.place_id)}"` : ''}>${esc(ev.place)}</span>` : ''}
            ${ev.desc ? `<div class="life-ev-desc">${esc(ev.desc)}</div>` : ''}
          </div>
        `).join('')}` : '';

      const notesHtml = Array.isArray(p.notes) && p.notes.length
        ? p.notes.map(n => `<p class="bio-copy">${esc(typeof n === 'string' ? n : (n.text || ''))}</p>`).join('')
        : (typeof p.notes === 'string' && p.notes
            ? `<p class="bio-copy">${esc(p.notes)}</p>`
            : '<p class="bio-copy">Registro estruturado segundo o Genealogical Proof Standard (GPS).</p>');

      tabBody = `
        ${pathHtml}
        <div style="display:flex;align-items:center;gap:8px;margin-bottom:10px;flex-wrap:wrap;">
          <span class="gps-pill gps-${esc(p.status)}">${esc(p.status)}</span>
          <span style="font-size:12px;color:var(--ink-3);">${flagBadge(p)} · ${esc(p.branch || 'Linhagem familiar')}</span>
        </div>
        ${notesHtml}
        ${artStrip}
        ${eventsHtml}
      `;
    } else if (state.personSubTab === 'family') {
      const renderRel = (title, ids) => {
        if (!ids || !ids.length) return '';
        return `
          <div class="drawer-section-title"><span>${title}</span><span class="muted">${ids.length}</span></div>
          <div style="display:flex;flex-direction:column;gap:6px;">
            ${ids.map(id => {
              const rp = peopleById[id];
              if (!rp) return '';
              return `<button class="path-step-btn" style="display:flex;justify-content:space-between;align-items:center;padding:8px 10px;" data-open-person="${esc(rp.id)}">
                <span><strong>${esc(rp.name)}</strong></span>
                <span style="color:var(--ink-3);font-size:11.5px;">${esc(lifespan(rp))}</span>
              </button>`;
            }).join('')}
          </div>`;
      };
      tabBody = [
        renderRel('Pais', p.parents),
        renderRel('Cônjuges', (p.spouses || []).map(s => s.id)),
        renderRel('Irmãos', p.siblings),
        renderRel('Filhos', p.children),
      ].join('') || '<p class="bio-copy">Sem parentes diretos adicionais cadastrados.</p>';
    } else if (state.personSubTab === 'sources') {
      const srcs = (p.sources || []).map(id => sourcesById[id]).filter(Boolean);
      const confs = DATA.conflicts.filter(c => c.pid === p.id);
      tabBody = `
        ${p.fs_id ? `<div class="bio-copy"><strong>FamilySearch ID:</strong> <code>${esc(p.fs_id)}</code></div>` : ''}
        <div class="drawer-section-title"><span>Fontes Citadas</span><span class="muted">${srcs.length}</span></div>
        ${srcs.map(s => `
          <div class="life-ev-row">
            <div class="life-ev-top"><span>${esc(s.id)} · ${esc(s.title)}</span></div>
            <div class="life-ev-desc">${esc(s.citation || s.repo)}</div>
          </div>
        `).join('') || '<p class="bio-copy">Nenhuma fonte vinculada.</p>'}
        ${confs.length ? `<div class="drawer-section-title"><span>Conflitos GPS Analisados</span></div>${confs.map(c => `
          <div class="life-ev-row">
            <div class="life-ev-top"><span>${esc(c.id)} · ${esc(c.status)}</span></div>
            <div class="life-ev-desc">${esc(c.res)}</div>
          </div>`).join('')}` : ''}
      `;
    } else if (state.personSubTab === 'media') {
      tabBody = arts.length ? `
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
          ${arts.map(a => `
            <div style="cursor:pointer;" data-open-artifact="${esc(a.id)}">
              <div class="artifact-paper"><img src="${esc(a.image)}" alt="${esc(a.title)}" style="height:120px;object-fit:cover;" /></div>
              <div style="font-size:12px;font-weight:500;margin-top:5px;">${esc(a.title)}</div>
              <div style="font-size:11px;color:var(--ink-3);">${esc(a.date)}</div>
            </div>`).join('')}
        </div>` : '<p class="bio-copy">Ainda não há fotografias ou digitalizações vinculadas diretamente a este ancestral. Veja o acervo completo na aba <strong>Artefatos</strong>.</p>';
    }

    personDrawerBody.innerHTML = `
      <div class="drawer-profile-head">
        <div class="drawer-avatar">${avatarHtml}</div>
        <div style="min-width:0;">
          <h2 class="drawer-name">${esc(p.name)}</h2>
          <div class="drawer-sub">${esc(genLabel(p.gen))}${life ? ` • ${esc(life)}` : ''}</div>
        </div>
      </div>

      <div class="drawer-actions">
        <button class="btn-solid" id="btnShowInTree" type="button">Mostrar na árvore</button>
        <button class="btn-outline" id="btnSetAsRoot" type="button">Centralizar raiz</button>
      </div>

      <div class="drawer-subtabs" role="tablist">
        <button class="drawer-subtab ${state.personSubTab === 'story' ? 'active' : ''}" data-subtab="story">História</button>
        <button class="drawer-subtab ${state.personSubTab === 'family' ? 'active' : ''}" data-subtab="family">Família</button>
        <button class="drawer-subtab ${state.personSubTab === 'sources' ? 'active' : ''}" data-subtab="sources">Fontes</button>
        <button class="drawer-subtab ${state.personSubTab === 'media' ? 'active' : ''}" data-subtab="media">Mídia</button>
      </div>

      ${tabBody}
    `;
  }

  personDrawerBody.addEventListener('click', e => {
    const st = e.target.closest('[data-subtab]');
    if (st) { state.personSubTab = st.dataset.subtab; renderPersonDrawer(); return; }
    if (e.target.closest('#btnShowInTree')) { focusPersonInFan(state.selectedPersonId); return; }
    if (e.target.closest('#btnSetAsRoot')) {
      state.rootId = state.selectedPersonId;
      layoutFan();
      switchView('tree');
      fitFan(true);
      return;
    }
    const op = e.target.closest('[data-open-person]');
    if (op) { openPersonDrawer(op.dataset.openPerson); return; }
    const oa = e.target.closest('[data-open-artifact]');
    if (oa) { openLightboxById(oa.dataset.openArtifact); return; }
    const jp = e.target.closest('[data-jump-place]');
    if (jp) { jumpToPlace(jp.dataset.jumpPlace); return; }
  });

  // =========================================================================
  // VIEW 2: ARTIFACTS (GALLERY + TABLE + DARK ARCHIVAL LIGHTBOX)
  // =========================================================================
  function renderArtifacts() {
    const gal = document.getElementById('artifactsGallery');
    const tbl = document.getElementById('artifactsTableWrap');
    gal.classList.toggle('hidden', state.artMode !== 'gallery');
    tbl.classList.toggle('hidden', state.artMode !== 'table');

    if (state.artMode === 'gallery') {
      const cols = Math.max(1, Math.min(5, Math.round(4 / state.artScale)));
      gal.style.columnCount = window.innerWidth <= 768 ? Math.max(1, Math.min(3, Math.round(2 / state.artScale))) : cols;
      gal.innerHTML = DATA.artifacts.map(a => `
        <article class="artifact-tile" data-open-artifact="${esc(a.id)}">
          <div class="artifact-paper">
            <img src="${esc(a.image)}" alt="${esc(a.title)}" loading="lazy" />
          </div>
          <div class="artifact-tile-meta">
            <div class="artifact-tile-title">${esc(a.title)}</div>
            <div class="artifact-tile-year">${esc(a.date)}</div>
          </div>
          <div class="artifact-tile-sub">${esc(a.category)} · ${esc(a.source_id)}</div>
        </article>
      `).join('');
    } else {
      tbl.innerHTML = `
        <div class="archival-table-card">
          <div class="archival-table-head">
            <h2>Acervo Primário &amp; Catálogo das ${DATA.sources.length} Fontes GPS</h2>
            <span style="font-size:12.5px;color:var(--ink-3);">${DATA.artifacts.length} digitalizações · ${DATA.sources.length} fontes auditadas</span>
          </div>
          <div class="table-scroll">
            <table class="archival-table">
              <thead>
                <tr><th>Data</th><th>Documento / Fonte</th><th>Categoria</th><th>Repositório / Citação</th></tr>
              </thead>
              <tbody>
                ${DATA.artifacts.map(a => `
                  <tr class="clickable-row" data-open-artifact="${esc(a.id)}">
                    <td style="white-space:nowrap;font-variant-numeric:tabular-nums;">${esc(a.date)}</td>
                    <td><strong>${esc(a.title)}</strong><div style="font-size:12px;color:var(--ink-3);">${esc(a.subtitle)}</div></td>
                    <td><span class="ev-type-tag">${esc(a.category)}</span></td>
                    <td style="color:var(--ink-2);">${esc(sourcesById[a.source_id]?.repo || a.source_id)}</td>
                  </tr>
                `).join('')}
                ${DATA.sources.map(s => `
                  <tr>
                    <td style="white-space:nowrap;color:var(--ink-3);">${esc(s.id)}</td>
                    <td><strong>${esc(s.title)}</strong></td>
                    <td><span class="ev-type-tag">${esc(s.type || 'Fonte')}</span></td>
                    <td style="color:var(--ink-2);">${esc(s.citation || s.repo)}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
      `;
    }
  }

  document.getElementById('artifactsSubTabs').addEventListener('click', e => {
    const b = e.target.closest('[data-art-mode]');
    if (!b) return;
    state.artMode = b.dataset.artMode;
    document.querySelectorAll('#artifactsSubTabs .seg-btn').forEach(el => {
      el.classList.toggle('active', el === b);
      el.setAttribute('aria-selected', String(el === b));
    });
    renderArtifacts();
  });
  document.getElementById('artZoomIn').addEventListener('click', () => {
    state.artScale = Math.min(1.6, +(state.artScale + 0.15).toFixed(2));
    document.getElementById('artZoomPct').textContent = `${Math.round(state.artScale * 100)}%`;
    renderArtifacts();
  });
  document.getElementById('artZoomOut').addEventListener('click', () => {
    state.artScale = Math.max(0.7, +(state.artScale - 0.15).toFixed(2));
    document.getElementById('artZoomPct').textContent = `${Math.round(state.artScale * 100)}%`;
    renderArtifacts();
  });
  document.getElementById('artFitBtn').addEventListener('click', () => {
    state.artScale = 1.0;
    document.getElementById('artZoomPct').textContent = '100%';
    renderArtifacts();
  });

  // Dark Archival Lightbox
  const lb = document.getElementById('artifactLightbox');
  const lbImg = document.getElementById('lbImg');
  const lbSidebar = document.getElementById('lbSidebar');

  function openLightboxById(artId) {
    const idx = DATA.artifacts.findIndex(a => a.id === artId);
    state.lbIndex = idx >= 0 ? idx : 0;
    state.lbZoom = 1;
    state.lbShowParsed = false;
    lb.classList.remove('hidden');
    renderLightbox();
  }
  function closeLightbox() { lb.classList.add('hidden'); }

  function renderLightbox() {
    const a = DATA.artifacts[state.lbIndex];
    if (!a) return;
    document.getElementById('lbDate').textContent = `${a.date}  ·  ${state.lbIndex + 1} / ${DATA.artifacts.length}`;
    lbImg.src = a.image;
    lbImg.alt = a.title;
    lbImg.style.transform = `scale(${state.lbZoom})`;
    document.getElementById('lbZoomPct').textContent = `${Math.round(state.lbZoom * 100)}%`;
    document.getElementById('lbCaptionTitle').textContent = a.title;
    document.getElementById('lbCaptionSub').textContent = a.subtitle;

    const peopleChips = (a.person_ids || []).map(pid => peopleById[pid]).filter(Boolean).map(p =>
      `<button class="lb-evidence-chip" style="width:auto;display:inline-flex;align-items:center;gap:6px;padding:5px 10px;margin:0 6px 6px 0;" data-lb-person="${esc(p.id)}">${esc(p.name)}</button>`
    ).join('');

    const content = state.lbShowParsed ? `
      <button id="lbBackOverview" class="lb-evidence-chip" style="margin-bottom:14px;">← Voltar ao resumo do documento</button>
      <div class="lb-parse-toggle">
        <button class="lb-parse-btn active" data-parse-view="parsed">Texto transcrito</button>
        <button class="lb-parse-btn" data-parse-view="original">Referência original</button>
      </div>
      <div id="lbTranscriptBox" class="lb-transcript-box">${esc(a.parsed_text)}</div>
    ` : `
      <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.06em;color:rgba(242,239,233,0.48);">${esc(a.category)} · ${esc(a.source_id)}</div>
      <h2 class="lb-h2">${esc(a.title)}</h2>
      <p class="lb-summary">${esc(a.summary)}</p>
      ${(a.evidence_links || []).map((ev, i) => `
        <button class="lb-evidence-chip" data-toggle-ev="${i}">
          <div>${ev.type === 'conflict' ? '⚖ ' : '✦ '}${esc(ev.label)}</div>
          <div class="lb-evidence-detail hidden" id="lbEvDetail${i}">${esc(ev.detail)}</div>
        </button>
      `).join('')}
      <button id="lbOpenParsed" class="lb-evidence-chip" style="margin-top:10px;border-color:rgba(255,255,255,0.26);font-weight:500;">
        ¶ Ler transcrição completa e análise paleográfica →
      </button>
      ${peopleChips ? `<div style="margin-top:18px;font-size:11px;text-transform:uppercase;letter-spacing:0.06em;color:rgba(242,239,233,0.48);margin-bottom:8px;">Pessoas citadas</div><div>${peopleChips}</div>` : ''}
    `;
    document.getElementById('lbSidebarContent').innerHTML = content;
  }

  document.getElementById('lbClose').addEventListener('click', closeLightbox);
  document.getElementById('lbPrev').addEventListener('click', () => {
    state.lbIndex = (state.lbIndex - 1 + DATA.artifacts.length) % DATA.artifacts.length;
    state.lbZoom = 1; state.lbShowParsed = false; renderLightbox();
  });
  document.getElementById('lbNext').addEventListener('click', () => {
    state.lbIndex = (state.lbIndex + 1) % DATA.artifacts.length;
    state.lbZoom = 1; state.lbShowParsed = false; renderLightbox();
  });
  document.getElementById('lbZoomIn').addEventListener('click', () => {
    state.lbZoom = Math.min(3, +(state.lbZoom + 0.25).toFixed(2));
    lbImg.style.transform = `scale(${state.lbZoom})`;
    document.getElementById('lbZoomPct').textContent = `${Math.round(state.lbZoom * 100)}%`;
  });
  document.getElementById('lbZoomOut').addEventListener('click', () => {
    state.lbZoom = Math.max(0.5, +(state.lbZoom - 0.25).toFixed(2));
    lbImg.style.transform = `scale(${state.lbZoom})`;
    document.getElementById('lbZoomPct').textContent = `${Math.round(state.lbZoom * 100)}%`;
  });
  document.getElementById('lbToggleInfo').addEventListener('click', e => {
    state.lbInfoOpen = !state.lbInfoOpen;
    lbSidebar.classList.toggle('collapsed', !state.lbInfoOpen);
    e.currentTarget.classList.toggle('active', state.lbInfoOpen);
  });
  document.getElementById('lbSidebarContent').addEventListener('click', e => {
    if (e.target.closest('#lbOpenParsed')) { state.lbShowParsed = true; renderLightbox(); return; }
    if (e.target.closest('#lbBackOverview')) { state.lbShowParsed = false; renderLightbox(); return; }
    const pv = e.target.closest('[data-parse-view]');
    if (pv) {
      const a = DATA.artifacts[state.lbIndex];
      document.querySelectorAll('.lb-parse-btn').forEach(b => b.classList.toggle('active', b === pv));
      document.getElementById('lbTranscriptBox').textContent = pv.dataset.parseView === 'parsed' ? a.parsed_text : a.original_text;
      return;
    }
    const evBtn = e.target.closest('[data-toggle-ev]');
    if (evBtn) {
      const det = document.getElementById(`lbEvDetail${evBtn.dataset.toggleEv}`);
      if (det) det.classList.toggle('hidden');
      return;
    }
    const lp = e.target.closest('[data-lb-person]');
    if (lp) { closeLightbox(); openPersonDrawer(lp.dataset.lbPerson); }
  });

  // =========================================================================
  // VIEW 3: TIMELINE (STORIES & ALL EVENTS)
  // =========================================================================
  function renderTimeline() {
    const el = document.getElementById('timelineContent');
    el.style.fontSize = `${Math.round(14 * state.tlScale)}px`;
    if (state.tlMode === 'stories') {
      el.innerHTML = DATA.stories.map(st => {
        const art = st.artifact_id ? artifactsById[st.artifact_id] : null;
        const chips = (st.person_ids || []).map(pid => peopleById[pid]).filter(Boolean).map(p => `
          <button class="person-chip" data-open-person="${esc(p.id)}">
            <span class="chip-avatar">${p.portrait ? `<img src="${esc(p.portrait)}" alt="" />` : esc(initials(p.name))}</span>
            <span>${esc(shortName(p.name))}</span>
          </button>
        `).join('');
        return `
          <article class="tl-row ${art ? '' : 'no-thumb'}">
            <div class="tl-year">${esc(st.year_label)}</div>
            <div class="tl-axis"><span class="tl-dot"></span></div>
            ${art ? `<div class="tl-thumb" data-open-artifact="${esc(art.id)}"><img src="${esc(art.image)}" alt="${esc(st.title)}" loading="lazy" /></div>` : ''}
            <div class="tl-body">
              <h3 ${art ? `data-open-artifact="${esc(art.id)}"` : st.place_id ? `data-jump-place="${esc(st.place_id)}"` : ''}>${esc(st.title)}</h3>
              <p>${esc(st.summary)}</p>
              <div class="tl-chips">
                ${chips}
                ${st.place_id && placesById[st.place_id] ? `<button class="person-chip" data-jump-place="${esc(st.place_id)}">📍 ${esc(placesById[st.place_id].name)}</button>` : ''}
              </div>
            </div>
          </article>
        `;
      }).join('');
    } else {
      const q = state.tlQuery.trim().toLowerCase();
      const filtered = DATA.all_events.filter(ev => {
        if (!q) return true;
        return `${ev.year} ${ev.name} ${ev.place} ${ev.desc} ${EVENT_LABELS[ev.type] || ''}`.toLowerCase().includes(q);
      });
      el.innerHTML = `
        <div class="events-filter-bar">
          <input id="tlEventsFilter" type="search" value="${esc(state.tlQuery)}" placeholder="Filtrar ${DATA.all_events.length} eventos por nome, ano ou cidade..." />
        </div>
        <div class="archival-table-card" style="padding:8px 6px;">
          ${filtered.slice(0, 300).map(ev => `
            <div class="ev-compact-row" data-open-person="${esc(ev.pid)}">
              <div class="ev-year">${esc(ev.year)}</div>
              <div><span class="ev-type-tag">${esc(EVENT_LABELS[ev.type] || ev.type)}</span></div>
              <div>
                <strong>${esc(ev.name)}</strong>
                ${ev.place ? `<span style="color:var(--ink-3);"> · ${esc(ev.place)}</span>` : ''}
                ${ev.desc ? `<div style="font-size:12px;color:var(--ink-2);margin-top:2px;">${esc(ev.desc)}</div>` : ''}
              </div>
            </div>
          `).join('')}
        </div>
      `;
      const inp = document.getElementById('tlEventsFilter');
      if (inp) {
        inp.focus();
        inp.setSelectionRange(inp.value.length, inp.value.length);
        inp.addEventListener('input', e => { state.tlQuery = e.target.value; renderTimeline(); });
      }
    }
  }

  document.getElementById('timelineSubTabs').addEventListener('click', e => {
    const b = e.target.closest('[data-tl-mode]');
    if (!b) return;
    state.tlMode = b.dataset.tlMode;
    document.querySelectorAll('#timelineSubTabs .seg-btn').forEach(el => {
      el.classList.toggle('active', el === b);
      el.setAttribute('aria-selected', String(el === b));
    });
    renderTimeline();
  });
  document.getElementById('tlZoomIn').addEventListener('click', () => {
    state.tlScale = Math.min(1.25, +(state.tlScale + 0.1).toFixed(2));
    document.getElementById('tlZoomPct').textContent = `${Math.round(state.tlScale * 100)}%`;
    renderTimeline();
  });
  document.getElementById('tlZoomOut').addEventListener('click', () => {
    state.tlScale = Math.max(0.85, +(state.tlScale - 0.1).toFixed(2));
    document.getElementById('tlZoomPct').textContent = `${Math.round(state.tlScale * 100)}%`;
    renderTimeline();
  });
  document.getElementById('tlTopBtn').addEventListener('click', () => {
    document.getElementById('view-timeline').scrollTo({ top: 0, behavior: 'smooth' });
  });

  // =========================================================================
  // VIEW 4: PLACES (INTERACTIVE LEAFLET MAP WITH DYNAMIC CLUSTERS + DRAWER)
  // =========================================================================
  let map = null;
  let markerLayer = null;
  const placeDrawer = document.getElementById('placeDrawer');
  const placeDrawerBody = document.getElementById('placeDrawerBody');

  function eraMatches(yr) {
    if (state.eraFilter === 'all') return true;
    if (!yr) return false;
    const [a, b] = state.eraFilter.split('-').map(Number);
    return yr >= a && yr <= b;
  }

  function initOrRefreshMap() {
    if (typeof window.L === 'undefined') {
      document.getElementById('placesMap').innerHTML = `<div style="padding:96px 24px;text-align:center;color:var(--ink-2);">Mapa interativo indisponível offline. Explore os ${DATA.places.length} lugares pela busca (⌘K).</div>`;
      return;
    }
    if (!map) {
      map = L.map('placesMap', {
        center: [12, -24],
        zoom: 3,
        minZoom: 2,
        maxZoom: 14,
        zoomControl: false,
      });
      L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 16,
        attribution: 'Tiles &copy; Esri',
      }).addTo(map);
      L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 16,
        opacity: 0.72,
      }).addTo(map);
      markerLayer = L.layerGroup().addTo(map);
      map.on('zoomend moveend', () => {
        document.getElementById('mapZoomReadout').textContent = `${map.getZoom()}x`;
        renderMapMarkers();
      });
      document.getElementById('mapZoomReadout').textContent = `${map.getZoom()}x`;
    }
    setTimeout(() => { map.invalidateSize(); renderMapMarkers(); }, 80);
  }

  function renderMapMarkers() {
    if (!map || !markerLayer) return;
    markerLayer.clearLayers();
    const z = map.getZoom();
    // Filter places by era
    const activePlaces = DATA.places.map(pl => {
      const evs = pl.events.filter(e => eraMatches(e.year));
      return { ...pl, filteredEvents: evs, filteredCount: evs.length };
    }).filter(pl => pl.filteredCount > 0 || (state.eraFilter === 'all' && pl.artifact_ids.length > 0));

    // Simple screen-space clustering so badges never collide (just like Tyler's map!)
    const clusterRadiusPx = z >= 9 ? 0 : z >= 6 ? 34 : 52;
    const clusters = [];
    for (const pl of activePlaces) {
      const pt = map.latLngToContainerPoint([pl.lat, pl.lng]);
      let target = null;
      if (clusterRadiusPx > 0) {
        for (const cl of clusters) {
          if (Math.hypot(cl.pt.x - pt.x, cl.pt.y - pt.y) < clusterRadiusPx) { target = cl; break; }
        }
      }
      if (target) {
        target.items.push(pl);
        target.count += pl.filteredCount;
      } else {
        clusters.push({ pt, items: [pl], count: pl.filteredCount });
      }
    }

    for (const cl of clusters) {
      const isSingle = cl.items.length === 1;
      const primary = cl.items[0];
      const avgLat = cl.items.reduce((s, p) => s + p.lat, 0) / cl.items.length;
      const avgLng = cl.items.reduce((s, p) => s + p.lng, 0) / cl.items.length;
      const isSelected = isSingle && primary.id === state.selectedPlaceId;
      const sizeCls = cl.count >= 40 ? 'lg' : cl.count <= 4 ? 'sm' : '';
      const label = isSingle ? primary.name : `${primary.name} +${cl.items.length - 1}`;

      const icon = L.divIcon({
        className: 'leaflet-custom-div',
        html: `<div class="place-badge-marker ${isSelected ? 'selected' : ''}">
          <div class="place-badge-dot ${sizeCls}">${cl.count}</div>
          <div class="place-badge-label">${esc(label)}</div>
        </div>`,
        iconSize: [120, 44],
        iconAnchor: [60, 16],
      });
      const m = L.marker([avgLat, avgLng], { icon }).addTo(markerLayer);
      m.on('click', () => {
        if (isSingle) {
          openPlaceDrawer(primary.id);
          map.flyTo([primary.lat, primary.lng], Math.max(z, 8), { duration: 0.65 });
        } else {
          const bounds = L.latLngBounds(cl.items.map(i => [i.lat, i.lng]));
          map.flyToBounds(bounds.pad(0.45), { maxZoom: Math.min(11, z + 3), duration: 0.65 });
        }
      });
    }
  }

  function jumpToPlace(placeId) {
    const pl = placesById[placeId];
    if (!pl) return;
    closePersonDrawer();
    switchView('places');
    setTimeout(() => {
      if (map) map.flyTo([pl.lat, pl.lng], 8, { duration: 0.7 });
      openPlaceDrawer(placeId);
    }, 140);
  }

  function openPlaceDrawer(placeId, filterText = '') {
    const pl = placesById[placeId];
    if (!pl) return;
    closePersonDrawer();
    state.selectedPlaceId = placeId;
    placeDrawer.classList.remove('closed');
    renderMapMarkers();

    const nearby = DATA.places
      .filter(other => other.id !== pl.id)
      .map(other => ({ other, d: Math.hypot(other.lat - pl.lat, other.lng - pl.lng) }))
      .filter(x => x.d < 2.2)
      .sort((a, b) => a.d - b.d)
      .slice(0, 5);

    const arts = (pl.artifact_ids || []).map(id => artifactsById[id]).filter(Boolean);
    const span = pl.min_year && pl.max_year ? (pl.min_year === pl.max_year ? `${pl.min_year}` : `${pl.min_year} – ${pl.max_year}`) : '';
    const f = COUNTRY_FLAGS[pl.country] || COUNTRY_FLAGS.BR;
    document.getElementById('placeDrawerEyebrow').textContent = `${f.emoji} ${f.label.toUpperCase()}`;

    const q = filterText.trim().toLowerCase();
    const evs = pl.events.filter(ev => {
      if (!eraMatches(ev.year)) return false;
      if (!q) return true;
      return `${ev.name} ${ev.year || ''} ${ev.type} ${ev.desc}`.toLowerCase().includes(q);
    });

    placeDrawerBody.innerHTML = `
      <h2 class="drawer-name">${esc(pl.name)}</h2>
      <div class="drawer-sub" style="margin-bottom:14px;">${esc(pl.region)}${span ? ` • ${esc(span)}` : ''}</div>

      ${nearby.length ? `
        <details class="path-accordion">
          <summary><span>${nearby.length} ${nearby.length === 1 ? 'lugar próximo' : 'lugares próximos'}</span><span>⌄</span></summary>
          <div class="path-chain">
            ${nearby.map(n => `<button class="path-step-btn" data-jump-place="${esc(n.other.id)}">${esc(n.other.name)} <span style="color:var(--ink-3);">(${n.other.count} eventos)</span></button>`).join('')}
          </div>
        </details>` : ''}

      ${arts.length ? `
        <div class="drawer-section-title"><span>Documentos deste lugar</span><span class="muted">${arts.length}</span></div>
        <div class="thumb-strip" style="margin-bottom:8px;">
          ${arts.map(a => `<div class="thumb-card" data-open-artifact="${esc(a.id)}" title="${esc(a.title)}"><img src="${esc(a.image)}" alt="${esc(a.title)}" /></div>`).join('')}
        </div>` : ''}

      <div class="drawer-section-title"><span>Pessoas e eventos</span><span class="muted">${evs.length}</span></div>
      <input id="placeEvFilter" class="drawer-filter-input" type="search" value="${esc(filterText)}" placeholder="Filtrar por nome, ano ou evento..." />
      <div>
        ${evs.map(ev => `
          <div class="life-ev-row" style="cursor:pointer;" data-open-person="${esc(ev.pid)}">
            <div class="life-ev-top">
              <span>${esc(ev.name)}</span>
              <span style="color:var(--ink-3);font-variant-numeric:tabular-nums;">${esc(ev.date || ev.year || 's/d')}</span>
            </div>
            <div class="life-ev-desc"><strong>${esc(EVENT_LABELS[ev.type] || ev.type)}</strong>${ev.desc ? ` — ${esc(ev.desc)}` : ''}</div>
          </div>
        `).join('') || '<p class="bio-copy">Nenhum evento corresponde ao filtro selecionado.</p>'}
      </div>
    `;

    const inp = document.getElementById('placeEvFilter');
    if (inp) {
      inp.addEventListener('input', e => {
        const pos = e.target.selectionStart;
        openPlaceDrawer(placeId, e.target.value);
        const again = document.getElementById('placeEvFilter');
        if (again) { again.focus(); again.setSelectionRange(pos, pos); }
      });
    }
  }

  function closePlaceDrawer() {
    placeDrawer.classList.add('closed');
    state.selectedPlaceId = null;
    if (map) renderMapMarkers();
  }
  document.getElementById('closePlaceDrawer').addEventListener('click', closePlaceDrawer);

  document.getElementById('eraPopover').addEventListener('click', e => {
    const b = e.target.closest('[data-era]');
    if (!b) return;
    state.eraFilter = b.dataset.era;
    document.getElementById('eraLabel').textContent = state.eraFilter === 'all' ? 'Todos os anos' : state.eraFilter;
    document.querySelectorAll('#eraPopover [data-era]').forEach(el => el.classList.toggle('active', el === b));
    closeAllPopovers();
    renderMapMarkers();
    if (state.selectedPlaceId) openPlaceDrawer(state.selectedPlaceId);
  });
  document.getElementById('mapZoomIn').addEventListener('click', () => map && map.zoomIn());
  document.getElementById('mapZoomOut').addEventListener('click', () => map && map.zoomOut());
  document.getElementById('mapFitBtn').addEventListener('click', () => map && map.flyTo([12, -24], 3, { duration: 0.7 }));

  // =========================================================================
  // VIEW 5: SUMMARY (EDITORIAL MONOGRAPH WITH ENGRAVED ROUTE MAPS)
  // =========================================================================
  let summaryRendered = false;

  function engravedMapSVG(kind) {
    if (kind === 'corradi_route') {
      return `
        <figure class="engraved-map-card">
          <svg viewBox="0 0 640 245" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Mapa ilustrado da rota dos Corradi de Roverè Veronese a Itaúna">
            <rect width="640" height="245" fill="#fbfaf6" rx="8"/>
            <!-- Subtle engraved mountain hachures near Roverè -->
            <g stroke="#cfc8ba" stroke-width="1" fill="none">
              <path d="M510 56 l10 -12 l10 12 M526 58 l12 -15 l12 15 M544 56 l9 -10 l9 10"/>
              <path d="M58 188 q35 -18 72 -6 t70 10" stroke-dasharray="2 3"/>
            </g>
            <!-- Dashed sea & land route -->
            <path d="M548 70 Q518 88 492 98 C410 132 300 175 210 188 Q155 190 112 162" fill="none" stroke="#527392" stroke-width="1.6" stroke-dasharray="4 4"/>
            <!-- Tiny steamship engraving -->
            <g transform="translate(334,132)" stroke="#4f7090" fill="none" stroke-width="1.2">
              <path d="M-16 8 L16 8 L12 14 L-13 14 Z" fill="#eef3f7"/>
              <rect x="-7" y="1" width="12" height="7"/>
              <rect x="-2" y="-5" width="4" height="6"/>
              <path d="M2 -7 q5 -5 11 -3" stroke-dasharray="2 2"/>
            </g>
            <!-- Nodes -->
            <g fill="#181818">
              <circle cx="548" cy="70" r="3.5"/>
              <circle cx="492" cy="98" r="3"/>
              <circle cx="210" cy="188" r="3.5"/>
              <circle cx="150" cy="176" r="2.8"/>
              <circle cx="112" cy="162" r="4" fill="#8c6239"/>
            </g>
            <!-- Typography -->
            <g font-family="Newsreader, Georgia, serif" fill="#2c2a26" font-size="13">
              <text x="548" y="34" text-anchor="middle" font-weight="500">Roverè Veronese</text>
              <text x="548" y="48" text-anchor="middle" font-size="10.5" fill="#777167" font-style="italic">XIII Comuni · Imp. Austríaco</text>
              <text x="488" y="116" text-anchor="middle" font-size="12">Gênova</text>
              <text x="342" y="164" text-anchor="middle" font-size="11.5" fill="#4f7090" font-style="italic">Vapor Tibet · 02/05/1888</text>
              <text x="216" y="208" text-anchor="middle" font-size="12">Rio de Janeiro</text>
              <text x="155" y="164" text-anchor="middle" font-size="11" fill="#6b665d">Itabirito</text>
              <text x="86" y="150" text-anchor="middle" font-weight="500">Itaúna, MG</text>
            </g>
            <!-- Compass rose -->
            <g transform="translate(592,196)" stroke="#9a9387" stroke-width="1" fill="none">
              <line x1="0" y1="-16" x2="0" y2="16"/><line x1="-12" y1="0" x2="12" y2="0"/>
              <polygon points="0,-16 3,-4 0,-7 -3,-4" fill="#6b665d" stroke="none"/>
              <text x="0" y="-20" text-anchor="middle" font-family="Newsreader, serif" font-size="9.5" fill="#6b665d" stroke="none">N</text>
            </g>
            <!-- Scale -->
            <g transform="translate(36,216)" stroke="#9a9387" stroke-width="1">
              <line x1="0" y1="0" x2="72" y2="0"/><line x1="0" y1="-3" x2="0" y2="3"/><line x1="72" y1="-3" x2="72" y2="3"/>
              <text x="36" y="14" text-anchor="middle" font-family="Inter, sans-serif" font-size="9.5" fill="#8c867b" stroke="none">~ 9.500 km · Atlântico</text>
            </g>
          </svg>
          <figcaption style="margin-top:10px;text-align:center;font-family:var(--serif);font-style:italic;font-size:13.5px;color:var(--editorial-blue);">
            Dos Montes Lessini sob o Império Austríaco ao desembarque no Rio de Janeiro (1888) e à fixação em Itabirito e Itaúna.
          </figcaption>
        </figure>`;
    }
    return `
      <figure class="engraved-map-card">
        <svg viewBox="0 0 640 240" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Mapa ilustrado da rota ibero-mineira dos Fortes Bustamante">
          <rect width="640" height="240" fill="#fbfaf6" rx="8"/>
          <g stroke="#cfc8ba" stroke-width="1" fill="none">
            <path d="M495 54 l10 -12 l10 12 M512 56 l10 -11 l10 11"/>
            <path d="M138 168 l9 -11 l9 11 M154 166 l11 -13 l11 13"/>
          </g>
          <path d="M512 68 Q484 90 462 110 C386 146 290 176 226 184 Q188 184 160 170 Q130 156 106 138" fill="none" stroke="#8c6239" stroke-width="1.6" stroke-dasharray="4 4"/>
          <g fill="#181818">
            <circle cx="512" cy="68" r="3.5"/>
            <circle cx="462" cy="110" r="3"/>
            <circle cx="226" cy="184" r="3.2"/>
            <circle cx="160" cy="170" r="3.2"/>
            <circle cx="106" cy="138" r="4" fill="#8c6239"/>
          </g>
          <g font-family="Newsreader, Georgia, serif" fill="#2c2a26" font-size="13">
            <text x="512" y="34" text-anchor="middle" font-weight="500">Cangas del Narcea</text>
            <text x="512" y="48" text-anchor="middle" font-size="10.5" fill="#777167" font-style="italic">Astúrias · 10/08/1364</text>
            <text x="456" y="128" text-anchor="middle" font-size="12">Vila de Ourém (1678)</text>
            <text x="234" y="204" text-anchor="middle" font-size="12">Rio &amp; Juiz de Fora (1713)</text>
            <text x="164" y="192" text-anchor="middle" font-size="11.5" fill="#6b665d">Pouso Alto</text>
            <text x="96" y="124" text-anchor="middle" font-weight="500">Itaúna, MG</text>
          </g>
          <g transform="translate(592,192)" stroke="#9a9387" stroke-width="1" fill="none">
            <line x1="0" y1="-15" x2="0" y2="15"/><line x1="-11" y1="0" x2="11" y2="0"/>
            <polygon points="0,-15 3,-4 0,-7 -3,-4" fill="#6b665d" stroke="none"/>
            <text x="0" y="-19" text-anchor="middle" font-family="Newsreader, serif" font-size="9.5" fill="#6b665d" stroke="none">N</text>
          </g>
        </svg>
        <figcaption style="margin-top:10px;text-align:center;font-family:var(--serif);font-style:italic;font-size:13.5px;color:var(--editorial-blue);">
          22 gerações contínuas: das Astúrias medievais (1364) a Ourém, à Sesmaria do Juiz de Fora (1713), Pouso Alto e Itaúna.
        </figcaption>
      </figure>`;
  }

  function renderSummary() {
    if (summaryRendered) return;
    summaryRendered = true;
    const ticks = document.getElementById('chapterTicks');
    const art = document.getElementById('summaryArticle');

    ticks.innerHTML = DATA.chapters.map((ch, idx) =>
      `<button class="chapter-tick ${idx === 0 ? 'active' : ''}" data-scroll-ch="${esc(ch.id)}" title="${esc(ch.title)}" aria-label="${esc(ch.title)}"></button>`
    ).join('');

    art.innerHTML = `
      <header class="summary-hero">
        <h1>Famílias Corradi &amp; Bustamante</h1>
        <p class="summary-sub">662 anos de história documentada entre a Europa e Minas Gerais · 1364–2026</p>
        <p class="summary-byline">Pesquisa, arquitetura documental GPS e site por <strong>Luca Bustamante Corradi</strong></p>
      </header>
      ${DATA.chapters.map(ch => {
        const figArt = ch.figure ? artifactsById[ch.figure.artifact_id] : null;
        const cites = (ch.citations || []).map(cid => `<sup class="cite-sup" data-show-source="${esc(cid)}" title="${esc(sourcesById[cid]?.title || cid)}">[${esc(cid)}]</sup>`).join('');
        return `
          <section class="summary-chapter" id="sec-${esc(ch.id)}">
            <div class="chapter-eyebrow">${esc(ch.eyebrow)}</div>
            <h2>${esc(ch.title)}</h2>
            ${ch.paragraphs.map((para, i) => `<p>${esc(para)}${i === ch.paragraphs.length - 1 ? cites : ''}</p>`).join('')}
            ${figArt ? `
              <figure class="summary-figure">
                <div class="summary-figure-frame" data-open-artifact="${esc(figArt.id)}">
                  <img src="${esc(figArt.image)}" alt="${esc(figArt.title)}" loading="lazy" />
                </div>
                <figcaption>${esc(ch.figure.caption)}</figcaption>
              </figure>` : ''}
            ${ch.map_illustration ? engravedMapSVG(ch.map_illustration) : ''}
          </section>`;
      }).join('')}
      <footer class="summary-colophon">
        <div><strong>Arquivo Histórico Familiar Corradi &amp; Bustamante</strong></div>
        <div style="margin-top:6px;font-size:13.5px;color:var(--ink-3);">
          ${DATA.meta.individuals_count} indivíduos · ${DATA.meta.families_count} núcleos familiares · ${DATA.meta.sources_count} fontes auditadas · ${DATA.meta.places_count} lugares históricos
        </div>
        <div style="margin-top:10px;">Feito por <strong>Luca Bustamante Corradi</strong> ❤️</div>
      </footer>
    `;

    // Track active chapter tick on scroll
    const scroller = document.getElementById('view-summary');
    scroller.addEventListener('scroll', () => {
      let activeId = DATA.chapters[0].id;
      for (const ch of DATA.chapters) {
        const sec = document.getElementById(`sec-${ch.id}`);
        if (sec && sec.getBoundingClientRect().top <= 180) activeId = ch.id;
      }
      document.querySelectorAll('.chapter-tick').forEach(t => t.classList.toggle('active', t.dataset.scrollCh === activeId));
    }, { passive: true });
  }

  document.getElementById('chapterTicks').addEventListener('click', e => {
    const b = e.target.closest('[data-scroll-ch]');
    if (!b) return;
    const sec = document.getElementById(`sec-${b.dataset.scrollCh}`);
    if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
  document.getElementById('printSummaryBtn').addEventListener('click', () => {
    closeAllPopovers();
    window.print();
  });

  // =========================================================================
  // GLOBAL SEARCH COMMAND PALETTE (⌘K)
  // =========================================================================
  const searchModal = document.getElementById('searchModal');
  const searchInput = document.getElementById('globalSearchInput');
  const searchResults = document.getElementById('searchResults');

  function openSearchModal() {
    closeAllPopovers();
    searchModal.classList.remove('hidden');
    searchInput.value = '';
    renderSearchResults('');
    setTimeout(() => searchInput.focus(), 30);
  }
  function closeSearchModal() { searchModal.classList.add('hidden'); }

  function renderSearchResults(raw) {
    const q = raw.trim().toLowerCase();
    const pMatches = DATA.people.filter(p => !q || `${p.name} ${p.id} ${p.birth_year || ''} ${p.birth_place} ${p.branch}`.toLowerCase().includes(q)).slice(0, 8);
    const plMatches = DATA.places.filter(pl => !q || `${pl.name} ${pl.region}`.toLowerCase().includes(q)).slice(0, 5);
    const artMatches = DATA.artifacts.filter(a => !q || `${a.title} ${a.subtitle} ${a.date}`.toLowerCase().includes(q)).slice(0, 4);

    let html = '';
    if (pMatches.length) {
      html += `<div class="search-group-label">Ancestrais (${pMatches.length})</div>` + pMatches.map(p => `
        <button class="search-row" data-sr-person="${esc(p.id)}">
          <span><strong>${esc(p.name)}</strong> <small>${esc(lifespan(p))}</small></span>
          <small>${flagBadge(p)} · Gen ${p.gen}</small>
        </button>`).join('');
    }
    if (plMatches.length) {
      html += `<div class="search-group-label">Lugares Históricos</div>` + plMatches.map(pl => `
        <button class="search-row" data-sr-place="${esc(pl.id)}">
          <span><strong>${esc(pl.name)}</strong> <small>${esc(pl.region)}</small></span>
          <small>${pl.count} eventos</small>
        </button>`).join('');
    }
    if (artMatches.length) {
      html += `<div class="search-group-label">Artefatos &amp; Documentos</div>` + artMatches.map(a => `
        <button class="search-row" data-sr-art="${esc(a.id)}">
          <span><strong>${esc(a.title)}</strong></span>
          <small>${esc(a.date)}</small>
        </button>`).join('');
    }
    searchResults.innerHTML = html || `<div style="padding:24px;text-align:center;color:var(--ink-3);">Nenhum resultado para "${esc(raw)}".</div>`;
  }

  document.getElementById('searchTriggerBtn').addEventListener('click', openSearchModal);
  document.getElementById('closeSearchModal').addEventListener('click', closeSearchModal);
  searchModal.addEventListener('click', e => { if (e.target === searchModal) closeSearchModal(); });
  searchInput.addEventListener('input', e => renderSearchResults(e.target.value));
  searchResults.addEventListener('click', e => {
    const p = e.target.closest('[data-sr-person]');
    if (p) { closeSearchModal(); openPersonDrawer(p.dataset.srPerson); focusPersonInFan(p.dataset.srPerson); return; }
    const pl = e.target.closest('[data-sr-place]');
    if (pl) { closeSearchModal(); jumpToPlace(pl.dataset.srPlace); return; }
    const a = e.target.closest('[data-sr-art]');
    if (a) { closeSearchModal(); openLightboxById(a.dataset.srArt); }
  });

  // =========================================================================
  // HERALDRY, HOUSES & CREDITS MODAL
  // =========================================================================
  const heraldryModal = document.getElementById('heraldryModal');
  function openHeraldryModal() {
    closeAllPopovers();
    heraldryModal.classList.remove('hidden');
    document.getElementById('heraldryModalBody').innerHTML = `
      <div class="house-mini-card" style="grid-column:1/-1;background:var(--surface);">
        <h4>Arquivo Genealógico Corradi &amp; Bustamante (1364–2026)</h4>
        <p>Pesquisa documental seguindo o <strong>Genealogical Proof Standard (GPS)</strong>: ${DATA.meta.individuals_count} indivíduos, ${DATA.meta.families_count} núcleos familiares, ${DATA.meta.sources_count} fontes auditadas e ${DATA.meta.places_count} localidades entre Brasil, Portugal, Espanha, Bélgica, Império Austríaco e Itália.</p>
        <p style="margin-top:8px;color:var(--ink);">Feito por <strong>Luca Bustamante Corradi</strong> ❤️ · <a href="grafo_genealogico.html" style="color:var(--editorial-blue);text-decoration:underline;">Abrir Atlas Heráldico completo ↗</a></p>
      </div>
      ${(DATA.houses || []).map(h => `
        <div class="house-mini-card">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
            <h4>${esc(h.label)}</h4>
            <span class="gps-pill gps-${esc(h.myth_status || 'PROVAVEL')}">${esc(h.myth_status || 'GPS')}</span>
          </div>
          <div style="font-size:12px;color:var(--ink-3);">${esc(h.subtitle)}</div>
          <p><strong>Brasonamento:</strong> ${esc(h.blazon)}</p>
          <p><strong>Mito / Memória:</strong> ${esc(h.myth_title)} — ${esc(h.myth_text)}</p>
        </div>
      `).join('')}
    `;
  }
  document.getElementById('heraldryInfoBtn').addEventListener('click', openHeraldryModal);
  document.getElementById('closeHeraldryModal').addEventListener('click', () => heraldryModal.classList.add('hidden'));
  heraldryModal.addEventListener('click', e => { if (e.target === heraldryModal) heraldryModal.classList.add('hidden'); });

  // =========================================================================
  // GLOBAL DELEGATED CLICK HANDLERS & KEYBOARD SHORTCUTS
  // =========================================================================
  document.addEventListener('click', e => {
    if (e.target.closest('#personDrawer') || e.target.closest('#searchModal') || e.target.closest('#artifactLightbox')) return;
    const op = e.target.closest('[data-open-person]');
    if (op) { openPersonDrawer(op.dataset.openPerson); return; }
    const oa = e.target.closest('[data-open-artifact]');
    if (oa) { openLightboxById(oa.dataset.openArtifact); return; }
    const jp = e.target.closest('[data-jump-place]');
    if (jp) { jumpToPlace(jp.dataset.jumpPlace); return; }
    const src = e.target.closest('[data-show-source]');
    if (src) {
      const s = sourcesById[src.dataset.showSource];
      if (s) {
        state.artMode = 'table';
        document.querySelectorAll('#artifactsSubTabs .seg-btn').forEach(el => el.classList.toggle('active', el.dataset.artMode === 'table'));
        switchView('artifacts');
      }
    }
  });

  window.addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if (searchModal.classList.contains('hidden')) openSearchModal();
      else closeSearchModal();
    } else if (e.key === 'Escape') {
      if (!lb.classList.contains('hidden')) closeLightbox();
      else if (!searchModal.classList.contains('hidden')) closeSearchModal();
      else if (!heraldryModal.classList.contains('hidden')) heraldryModal.classList.add('hidden');
      else { closePersonDrawer(); closePlaceDrawer(); closeAllPopovers(); }
    } else if (!lb.classList.contains('hidden')) {
      if (e.key === 'ArrowLeft') document.getElementById('lbPrev').click();
      if (e.key === 'ArrowRight') document.getElementById('lbNext').click();
    }
  });

  window.addEventListener('resize', () => {
    if (state.view === 'tree' && state.chartMode === 'fan') {
      resizeFan();
      drawFan();
    } else if (state.view === 'artifacts') {
      renderArtifacts();
    }
  });

  // =========================================================================
  // BOOTSTRAP
  // =========================================================================
  layoutFan();
  resizeFan();
  fitFan(false);
})();
