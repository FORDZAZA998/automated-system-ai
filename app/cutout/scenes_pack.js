/*
 * Modular Editable 2D Paper-Cutout Vector Scene Blueprint Engine
 * Matches the clean flat-vector + bold ink outline style of the 4 reference scenes
 * and supports real-time editing of sky, celestial, horizons, ground, 34 props, labels & animations.
 */
window.CutoutScenePack = (function () {
  const INK = "#1b2234";

  function rr(c, x, y, w, h, r) {
    const rad = Math.min(r || 0, Math.abs(w) / 2, Math.abs(h) / 2);
    c.beginPath();
    c.moveTo(x + rad, y);
    c.arcTo(x + w, y, x + w, y + h, rad);
    c.arcTo(x + w, y + h, x, y + h, rad);
    c.arcTo(x, y + h, x, y, rad);
    c.arcTo(x, y, x + w, y, rad);
    c.closePath();
  }

  function hash01(n) {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return x - Math.floor(x);
  }

  function shadeColor(hex, percent) {
    if (!hex || typeof hex !== "string" || !hex.startsWith("#") || hex.length < 7) return hex || "#64748b";
    const num = parseInt(hex.slice(1, 7), 16);
    const r = Math.min(255, Math.max(0, ((num >> 16) & 255) + percent));
    const g = Math.min(255, Math.max(0, ((num >> 8) & 255) + percent));
    const b = Math.min(255, Math.max(0, (num & 255) + percent));
    return `rgb(${r},${g},${b})`;
  }

  // =========================================================================
  // 1. PORTRAIT CARD & FALLBACK
  // =========================================================================
  function drawPortraitCard(c, W, H, t, state) {
    const pal = (state.scene && state.scene.palette) || {};
    const bg = c.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, pal.wall_top || "#1e293b");
    bg.addColorStop(1, pal.wall_bottom || "#0f172a");
    c.fillStyle = bg;
    c.fillRect(0, 0, W, H);

    const rg = c.createRadialGradient(W * 0.5, H * 0.44, 20, W * 0.5, H * 0.44, Math.max(W, H) * 0.55);
    rg.addColorStop(0, pal.halo || "rgba(99, 102, 241, 0.34)");
    rg.addColorStop(1, "rgba(15, 23, 42, 0)");
    c.fillStyle = rg;
    c.fillRect(0, 0, W, H);

    c.strokeStyle = "rgba(255,255,255,0.08)";
    c.lineWidth = 4;
    c.beginPath(); c.arc(W * 0.5, H * 0.44, Math.min(W, H) * 0.36, 0, Math.PI * 2); c.stroke();
    c.fillStyle = "rgba(0,0,0,0.28)";
    c.beginPath(); c.ellipse(W * 0.5, H * 0.89, W * 0.26, 16, 0, 0, Math.PI * 2); c.fill();
  }

  // =========================================================================
  // 2. CELESTIAL BODIES (Sun, Moon, Ringed Planet, Twin Planets, Nebula)
  // =========================================================================
  function drawCelestial(c, W, H, t, cel) {
    if (!cel || cel.type === "none") return;
    const cx = (cel.x != null ? cel.x : 0.78) * W;
    const cy = (cel.y != null ? cel.y : 0.22) * H;
    const sz = (cel.size != null ? cel.size : 1.0) * Math.min(W, H) * 0.095;
    const col = cel.color || "#fef08a";
    const ringCol = cel.ring_color || "#f472b6";

    c.save();
    if (cel.type === "nebula") {
      for (let i = 0; i < 4; i++) {
        const nx = cx + (i - 1.5) * sz * 1.4;
        const ny = cy + Math.sin(i * 1.7 + t * 0.4) * sz * 0.4;
        const g = c.createRadialGradient(nx, ny, sz * 0.1, nx, ny, sz * 2.1);
        g.addColorStop(0, i % 2 === 0 ? "rgba(192, 132, 252, 0.35)" : "rgba(56, 189, 248, 0.28)");
        g.addColorStop(1, "rgba(0,0,0,0)");
        c.fillStyle = g;
        c.beginPath(); c.arc(nx, ny, sz * 2.1, 0, Math.PI * 2); c.fill();
      }
    } else if (cel.type === "sun") {
      // Flat storybook sun rays
      c.save();
      c.translate(cx, cy);
      c.rotate(t * 0.12);
      c.fillStyle = "rgba(254, 240, 138, 0.25)";
      c.beginPath(); c.arc(0, 0, sz * 1.45, 0, Math.PI * 2); c.fill();
      c.strokeStyle = col;
      c.lineWidth = 6;
      c.lineCap = "round";
      for (let r = 0; r < 12; r++) {
        const a = (r / 12) * Math.PI * 2;
        c.beginPath();
        c.moveTo(Math.cos(a) * sz * 1.15, Math.sin(a) * sz * 1.15);
        c.lineTo(Math.cos(a) * sz * 1.45, Math.sin(a) * sz * 1.45);
        c.stroke();
      }
      c.restore();
      c.fillStyle = col;
      c.strokeStyle = INK;
      c.lineWidth = 3.5;
      c.beginPath(); c.arc(cx, cy, sz, 0, Math.PI * 2); c.fill(); c.stroke();
    } else if (cel.type === "moon") {
      c.fillStyle = "rgba(254, 249, 195, 0.18)";
      c.beginPath(); c.arc(cx, cy, sz * 1.45, 0, Math.PI * 2); c.fill();
      c.fillStyle = col;
      c.strokeStyle = INK;
      c.lineWidth = 3.5;
      c.beginPath(); c.arc(cx, cy, sz, 0, Math.PI * 2); c.fill(); c.stroke();
      // Cute 2D craters
      c.fillStyle = "rgba(0,0,0,0.10)";
      c.beginPath(); c.arc(cx - sz * 0.3, cy - sz * 0.18, sz * 0.22, 0, Math.PI * 2); c.fill();
      c.beginPath(); c.arc(cx + sz * 0.28, cy + sz * 0.25, sz * 0.16, 0, Math.PI * 2); c.fill();
      c.beginPath(); c.arc(cx + sz * 0.18, cy - sz * 0.32, sz * 0.10, 0, Math.PI * 2); c.fill();
    } else if (cel.type === "ringed_planet" || cel.type === "twin_planets") {
      const bob = Math.sin(t * 0.8) * 5;
      c.save();
      c.translate(cx, cy + bob);
      // Back half of ring
      c.save();
      c.rotate(-0.26);
      c.strokeStyle = ringCol;
      c.lineWidth = Math.max(10, sz * 0.20);
      c.beginPath(); c.ellipse(0, 0, sz * 2.1, sz * 0.45, 0, Math.PI, Math.PI * 2); c.stroke();
      c.restore();

      // Planet sphere
      c.fillStyle = col;
      c.strokeStyle = INK;
      c.lineWidth = 4;
      c.beginPath(); c.arc(0, 0, sz * 1.12, 0, Math.PI * 2); c.fill(); c.stroke();

      // Flat vector planet bands
      c.save();
      c.beginPath(); c.arc(0, 0, sz * 1.09, 0, Math.PI * 2); c.clip();
      c.fillStyle = shadeColor(col, -24);
      c.fillRect(-sz * 1.2, -sz * 0.55, sz * 2.4, sz * 0.26);
      c.fillStyle = shadeColor(col, 24);
      c.fillRect(-sz * 1.2, sz * 0.08, sz * 2.4, sz * 0.22);
      c.fillStyle = "rgba(0,0,0,0.16)";
      c.beginPath(); c.arc(sz * 0.42, sz * 0.25, sz * 1.15, 0, Math.PI * 2); c.fill();
      c.restore();

      // Front half of ring
      c.save();
      c.rotate(-0.26);
      c.strokeStyle = INK;
      c.lineWidth = Math.max(14, sz * 0.25);
      c.beginPath(); c.ellipse(0, 0, sz * 2.1, sz * 0.45, 0, 0, Math.PI); c.stroke();
      c.strokeStyle = ringCol;
      c.lineWidth = Math.max(9, sz * 0.18);
      c.beginPath(); c.ellipse(0, 0, sz * 2.1, sz * 0.45, 0, 0, Math.PI); c.stroke();
      c.restore();

      if (cel.type === "twin_planets") {
        c.fillStyle = ringCol;
        c.strokeStyle = INK;
        c.lineWidth = 3.5;
        c.beginPath(); c.arc(-sz * 2.0, -sz * 0.65, sz * 0.48, 0, Math.PI * 2); c.fill(); c.stroke();
      }
      c.restore();
    }
    c.restore();
  }

  // =========================================================================
  // 3. BACKDROP HORIZONS (Mountains, Hills, Forest, Skyline, Dunes, Craters, Temples, Waves)
  // =========================================================================
  function drawBackdropLayer(c, W, H, t, layer, idx) {
    const type = layer.type || "rolling_hills";
    const baseY = (layer.y != null ? layer.y : 0.65) * H;
    const hAmp = (layer.height != null ? layer.height : 0.20) * H;
    const col = layer.color || "#334155";
    const count = Math.max(3, Math.min(14, Number(layer.count) || 5));

    c.save();
    c.fillStyle = col;
    c.strokeStyle = INK;
    c.lineWidth = 3.5;

    if (type === "mountains") {
      c.beginPath();
      c.moveTo(-20, H);
      const step = (W + 40) / count;
      for (let i = 0; i <= count; i++) {
        const px = -20 + i * step;
        const peakX = px + step * 0.5;
        const peakH = hAmp * (0.65 + hash01(idx * 17 + i * 3.1) * 0.55);
        c.lineTo(px, baseY);
        if (i < count) {
          c.lineTo(peakX, baseY - peakH);
        }
      }
      c.lineTo(W + 20, H);
      c.closePath();
      c.fill();
      c.stroke();

      // Flat shaded side + snow/highlight facets
      for (let i = 0; i < count; i++) {
        const px = -20 + i * step;
        const peakX = px + step * 0.5;
        const peakH = hAmp * (0.65 + hash01(idx * 17 + i * 3.1) * 0.55);
        c.fillStyle = "rgba(0,0,0,0.14)";
        c.beginPath();
        c.moveTo(peakX, baseY - peakH);
        c.lineTo(px + step, baseY);
        c.lineTo(peakX + step * 0.08, baseY);
        c.closePath();
        c.fill();
      }
    } else if (type === "rolling_hills" || type === "dunes") {
      c.beginPath();
      c.moveTo(-20, H);
      c.lineTo(-20, baseY);
      const segW = (W + 40) / count;
      for (let i = 0; i < count; i++) {
        const x1 = -20 + i * segW;
        const x2 = x1 + segW;
        const crestY = baseY - hAmp * (0.45 + hash01(idx * 11 + i * 5.7) * 0.6);
        c.quadraticCurveTo((x1 + x2) / 2, crestY, x2, baseY + (i % 2 === 0 ? 10 : -8));
      }
      c.lineTo(W + 20, H);
      c.closePath();
      c.fill();
      c.stroke();
    } else if (type === "forest_silhouette") {
      c.beginPath();
      c.moveTo(-20, H);
      c.lineTo(-20, baseY);
      const n = Math.max(10, count * 3);
      const step = (W + 40) / n;
      for (let i = 0; i < n; i++) {
        const x = -20 + i * step;
        const th = hAmp * (0.45 + hash01(idx * 23 + i * 7.3) * 0.75);
        const sway = Math.sin(t * 1.1 + i) * 3;
        c.lineTo(x + step * 0.5 + sway, baseY - th);
        c.lineTo(x + step, baseY - th * 0.22);
      }
      c.lineTo(W + 20, H);
      c.closePath();
      c.fill();
      c.stroke();
    } else if (type === "city_skyline") {
      const n = Math.max(8, count * 2);
      const bw = (W + 40) / n;
      for (let i = 0; i < n; i++) {
        const bx = -10 + i * bw;
        const bh = hAmp * (0.45 + hash01(idx * 9 + i * 4.3) * 0.95);
        const by = baseY - bh;
        c.fillStyle = col;
        c.fillRect(bx, by, bw - 6, H - by);
        c.strokeRect(bx, by, bw - 6, H - by);
        // Flat lit windows
        c.fillStyle = "rgba(253, 224, 71, 0.55)";
        for (let wy = by + 16; wy < baseY - 12; wy += 24) {
          for (let wx = bx + 10; wx < bx + bw - 22; wx += 20) {
            if (hash01(wx * 0.13 + wy * 0.29) > 0.42) {
              c.fillRect(wx, wy, 10, 13);
            }
          }
        }
      }
    } else if (type === "craters") {
      // Alien jagged ridge + crater rims
      c.beginPath();
      c.moveTo(-20, H);
      const seg = (W + 40) / (count * 2);
      for (let i = 0; i <= count * 2; i++) {
        const x = -20 + i * seg;
        const bump = (i % 2 === 0 ? 0.2 : 0.85) * hAmp * (0.55 + hash01(idx * 13 + i * 3.9) * 0.6);
        c.lineTo(x, baseY - bump);
      }
      c.lineTo(W + 20, H);
      c.closePath();
      c.fill();
      c.stroke();
    } else if (type === "temple_roofs") {
      // Classic Thai tiered roof silhouettes on horizon
      c.fillRect(-10, baseY, W + 20, H - baseY);
      const step = W / count;
      for (let i = 0; i < count; i++) {
        const rx = i * step + step * 0.5;
        const rh = hAmp * (0.55 + hash01(i * 4.1) * 0.5);
        c.beginPath();
        c.moveTo(rx - step * 0.42, baseY + 4);
        c.quadraticCurveTo(rx - step * 0.12, baseY - rh * 0.4, rx, baseY - rh);
        c.quadraticCurveTo(rx + step * 0.12, baseY - rh * 0.4, rx + step * 0.42, baseY + 4);
        c.closePath();
        c.fill();
        c.stroke();
      }
    } else if (type === "ocean_waves") {
      const waveLen = Math.max(120, W / count);
      const shift = (t * (38 + idx * 18)) % waveLen;
      c.beginPath();
      c.moveTo(-waveLen, H);
      for (let x = -waveLen; x <= W + waveLen; x += waveLen) {
        const sx = x - shift;
        c.quadraticCurveTo(sx + waveLen * 0.5, baseY - hAmp * 0.32, sx + waveLen, baseY);
      }
      c.lineTo(W + waveLen, H);
      c.closePath();
      c.fill();
      c.stroke();
    }
    c.restore();
  }

  // =========================================================================
  // 4. GROUND SURFACES (Grass, Road, Dirt Path, Tile, Sand, Alien Rock, Water, Wood, Snow)
  // =========================================================================
  function drawGround(c, W, H, t, gnd) {
    if (!gnd) return;
    const type = gnd.type || "grass";
    const gy = (gnd.y != null ? gnd.y : 0.72) * H;
    const col = gnd.color || "#3f6212";
    const acc = gnd.accent_color || shadeColor(col, 25);

    c.save();
    c.fillStyle = col;
    c.fillRect(0, gy, W, H - gy);
    c.strokeStyle = INK;
    c.lineWidth = 4;
    c.beginPath(); c.moveTo(0, gy); c.lineTo(W, gy); c.stroke();

    if (type === "grass") {
      // Soft top highlight strip + flat grass tufts
      c.fillStyle = acc;
      c.fillRect(0, gy + 2, W, 16);
      c.fillStyle = shadeColor(col, -16);
      for (let i = 0; i < 18; i++) {
        const tx = hash01(i * 4.7) * W;
        const ty = gy + 24 + hash01(i * 9.3) * (H - gy - 40);
        c.beginPath();
        c.moveTo(tx - 10, ty); c.lineTo(tx - 4, ty - 14); c.lineTo(tx, ty);
        c.lineTo(tx + 5, ty - 16); c.lineTo(tx + 11, ty);
        c.fill();
      }
    } else if (type === "road") {
      // Sidewalk curb + asphalt + dashed center stripes
      c.fillStyle = "#94a3b8";
      c.fillRect(0, gy, W, 24);
      c.strokeStyle = INK;
      c.lineWidth = 3;
      c.beginPath(); c.moveTo(0, gy + 24); c.lineTo(W, gy + 24); c.stroke();
      c.fillStyle = acc || "#facc15";
      const midY = gy + (H - gy) * 0.56;
      for (let x = 20; x < W; x += 140) {
        rr(c, x, midY, 80, 12, 4);
        c.fill();
      }
    } else if (type === "dirt_path") {
      // Winding flat-vector trail
      c.fillStyle = acc;
      c.beginPath();
      c.moveTo(W * 0.36, gy);
      c.quadraticCurveTo(W * 0.44, gy + (H - gy) * 0.5, W * 0.24, H);
      c.lineTo(W * 0.72, H);
      c.quadraticCurveTo(W * 0.58, gy + (H - gy) * 0.5, W * 0.60, gy);
      c.closePath();
      c.fill();
      c.strokeStyle = "rgba(0,0,0,0.18)";
      c.lineWidth = 3;
      c.stroke();
    } else if (type === "tile_floor") {
      c.strokeStyle = "rgba(0,0,0,0.16)";
      c.lineWidth = 2.5;
      const tileW = 84;
      const tileH = 44;
      for (let y = gy; y < H; y += tileH) {
        c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke();
      }
      for (let x = 0; x < W; x += tileW) {
        c.beginPath(); c.moveTo(x, gy); c.lineTo(x, H); c.stroke();
      }
      c.fillStyle = acc;
      c.globalAlpha = 0.22;
      for (let row = 0; row < 8; row++) {
        for (let colIdx = 0; colIdx < 24; colIdx++) {
          if ((row + colIdx) % 2 === 0) {
            c.fillRect(colIdx * tileW, gy + row * tileH, tileW, tileH);
          }
        }
      }
      c.globalAlpha = 1;
    } else if (type === "wood_floor") {
      c.strokeStyle = "rgba(0,0,0,0.20)";
      c.lineWidth = 2.5;
      for (let y = gy + 28; y < H; y += 30) {
        c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke();
      }
    } else if (type === "alien_rock" || type === "sand") {
      // Elliptical craters or sand ripples
      for (let i = 0; i < 8; i++) {
        const cx = hash01(i * 6.3 + 2) * W;
        const cy = gy + 32 + hash01(i * 8.1 + 5) * (H - gy - 55);
        const rx = 28 + hash01(i * 3.7) * 52;
        const ry = rx * 0.28;
        c.fillStyle = shadeColor(col, -22);
        c.strokeStyle = acc;
        c.lineWidth = 3;
        c.beginPath(); c.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); c.fill(); c.stroke();
      }
    } else if (type === "water") {
      c.strokeStyle = acc;
      c.lineWidth = 4;
      for (let r = 0; r < 5; r++) {
        const wy = gy + 26 + r * ((H - gy) * 0.18);
        const shift = Math.sin(t * 2.2 + r) * 26;
        c.beginPath();
        for (let x = -40; x < W + 40; x += 110) {
          c.moveTo(x + shift, wy);
          c.quadraticCurveTo(x + shift + 30, wy - 10, x + shift + 60, wy);
        }
        c.stroke();
      }
    } else if (type === "snow") {
      c.fillStyle = "#ffffff";
      c.beginPath();
      c.moveTo(0, gy + 10);
      for (let x = 0; x <= W; x += 180) {
        c.quadraticCurveTo(x + 90, gy - 14, x + 180, gy + 10);
      }
      c.lineTo(W, gy + 36);
      c.lineTo(0, gy + 36);
      c.closePath();
      c.fill();
    }
    c.restore();
  }

  // =========================================================================
  // 5. 34 MODULAR 2D PAPER-CUTOUT VECTOR PROPS (Crisp Flat Style + Ink Outlines)
  // =========================================================================
  function drawElement(c, W, H, t, el, idx) {
    const type = el.type || "pine_tree";
    const px = (el.x != null ? el.x : 0.5) * W;
    const py = (el.y != null ? el.y : 0.74) * H;
    const sc = (el.scale != null ? el.scale : 1.0) * (Math.min(W, H) / 1080);
    const col = el.color || "#2f6f4e";
    const acc = el.accent || "#f59e0b";
    const label = el.label || "";
    const anim = el.anim || "none";

    let rot = 0;
    let dy = 0;
    let dx = 0;
    let pulseSc = 1;
    if (anim === "sway") rot = Math.sin(t * 1.8 + idx * 1.3) * 0.045;
    else if (anim === "bob") dy = Math.sin(t * 2.4 + idx) * 10 * sc;
    else if (anim === "pulse") pulseSc = 1 + Math.sin(t * 3.0 + idx) * 0.05;
    else if (anim === "drift") dx = Math.sin(t * 0.5 + idx * 2) * 34 * sc;
    else if (anim === "spin") rot = t * 0.5;

    c.save();
    c.translate(px + dx, py + dy);
    if (el.flip) c.scale(-1, 1);
    c.rotate(rot);
    c.scale(sc * pulseSc, sc * pulseSc);

    c.lineJoin = "round";
    c.lineCap = "round";
    c.strokeStyle = INK;
    c.lineWidth = 4;

    // Ground contact shadow for grounded objects
    if (!["cloud", "ufo", "rocket", "planet_small", "satellite", "lantern_string", "window_frame"].includes(type)) {
      c.fillStyle = "rgba(0,0,0,0.20)";
      c.beginPath(); c.ellipse(0, 6, 58, 12, 0, 0, Math.PI * 2); c.fill();
    }

    switch (type) {
      case "pine_tree": {
        c.fillStyle = "#5c3d2e";
        rr(c, -18, -80, 36, 86, 6); c.fill(); c.stroke();
        const tiers = [
          { y: -62, w: 96, h: 105 },
          { y: -135, w: 78, h: 95 },
          { y: -200, w: 58, h: 85 },
        ];
        for (const tr of tiers) {
          c.fillStyle = col;
          c.beginPath();
          c.moveTo(0, tr.y - tr.h);
          c.lineTo(tr.w, tr.y);
          c.lineTo(-tr.w, tr.y);
          c.closePath();
          c.fill(); c.stroke();
          // Flat highlight left half
          c.fillStyle = "rgba(255,255,255,0.12)";
          c.beginPath();
          c.moveTo(0, tr.y - tr.h + 6);
          c.lineTo(0, tr.y - 3);
          c.lineTo(-tr.w + 8, tr.y - 3);
          c.closePath();
          c.fill();
        }
        break;
      }

      case "broad_tree": {
        c.fillStyle = "#6b4423";
        c.beginPath();
        c.moveTo(-26, 4); c.lineTo(-16, -155); c.lineTo(16, -155); c.lineTo(26, 4);
        c.closePath(); c.fill(); c.stroke();
        // Branches
        c.lineWidth = 12; c.strokeStyle = "#6b4423";
        c.beginPath(); c.moveTo(-6, -110); c.lineTo(-55, -160); c.moveTo(6, -120); c.lineTo(52, -168); c.stroke();
        c.lineWidth = 4; c.strokeStyle = INK;
        // Layered rounded canopy
        const puffs = [[-64, -185, 56], [62, -185, 56], [-34, -238, 62], [38, -235, 60], [0, -205, 72]];
        c.fillStyle = col;
        for (const [bx, by, br] of puffs) {
          c.beginPath(); c.arc(bx, by, br, 0, Math.PI * 2); c.fill(); c.stroke();
        }
        c.fillStyle = shadeColor(col, 24);
        c.beginPath(); c.arc(-20, -236, 36, 0, Math.PI * 2); c.fill();
        break;
      }

      case "palm_tree": {
        // Curved segmented trunk
        c.strokeStyle = INK; c.lineWidth = 28;
        c.beginPath(); c.moveTo(0, 4); c.quadraticCurveTo(-24, -130, 20, -255); c.stroke();
        c.strokeStyle = "#9a6b3d"; c.lineWidth = 20;
        c.beginPath(); c.moveTo(0, 4); c.quadraticCurveTo(-24, -130, 20, -255); c.stroke();
        // Swaying palm fronds
        c.save();
        c.translate(20, -255);
        c.fillStyle = col; c.strokeStyle = INK; c.lineWidth = 3.5;
        const angles = [-2.5, -1.9, -1.2, -0.4, 0.25, 0.9];
        for (const a of angles) {
          c.save();
          c.rotate(a + Math.sin(t * 2 + a) * 0.06);
          c.beginPath();
          c.moveTo(0, 0);
          c.quadraticCurveTo(56, -34, 118, 12);
          c.quadraticCurveTo(58, -4, 0, 8);
          c.closePath();
          c.fill(); c.stroke();
          c.restore();
        }
        // Coconuts
        c.fillStyle = "#5c3a21";
        c.beginPath(); c.arc(-8, 12, 11, 0, Math.PI * 2); c.arc(10, 14, 11, 0, Math.PI * 2); c.fill(); c.stroke();
        c.restore();
        break;
      }

      case "mushroom": {
        c.fillStyle = "#f5ebe0";
        rr(c, -22, -74, 44, 76, 14); c.fill(); c.stroke();
        c.fillStyle = col;
        c.beginPath();
        c.ellipse(0, -70, 62, 42, 0, Math.PI, Math.PI * 2);
        c.quadraticCurveTo(62, -52, 0, -54);
        c.quadraticCurveTo(-62, -52, -62, -70);
        c.closePath();
        c.fill(); c.stroke();
        c.fillStyle = acc || "#fef9c3";
        c.beginPath(); c.arc(-28, -82, 10, 0, Math.PI * 2); c.arc(18, -90, 12, 0, Math.PI * 2); c.arc(34, -68, 8, 0, Math.PI * 2); c.fill();
        break;
      }

      case "bush": {
        c.fillStyle = col;
        c.beginPath();
        c.arc(-44, -26, 34, 0, Math.PI * 2);
        c.arc(44, -24, 32, 0, Math.PI * 2);
        c.arc(0, -42, 46, 0, Math.PI * 2);
        c.fill(); c.stroke();
        c.fillStyle = acc;
        for (const [bx, by] of [[-26, -34], [12, -52], [32, -26], [-8, -18]]) {
          c.beginPath(); c.arc(bx, by, 5, 0, Math.PI * 2); c.fill();
        }
        break;
      }

      case "rock": {
        c.fillStyle = col;
        c.beginPath();
        c.moveTo(-64, 4); c.lineTo(-50, -48); c.lineTo(-10, -72); c.lineTo(42, -54); c.lineTo(66, 4);
        c.closePath(); c.fill(); c.stroke();
        c.fillStyle = "rgba(255,255,255,0.16)";
        c.beginPath(); c.moveTo(-50, -48); c.lineTo(-10, -72); c.lineTo(2, 4); c.lineTo(-64, 4); c.closePath(); c.fill();
        break;
      }

      case "crystal": {
        const shards = [[-36, 0, -54, -95, -14, -108, -4, 0], [8, 0, 28, -118, 56, -98, 42, 0], [-18, 0, -6, -158, 22, -142, 24, 0]];
        for (let k = 0; k < shards.length; k++) {
          const s = shards[k];
          c.fillStyle = k === 2 ? col : acc;
          c.beginPath();
          c.moveTo(s[0], s[1]); c.lineTo(s[2], s[3]); c.lineTo(s[4], s[5]); c.lineTo(s[6], s[7]);
          c.closePath(); c.fill(); c.stroke();
        }
        // Subtle glow halo
        const g = c.createRadialGradient(4, -90, 10, 4, -90, 95);
        g.addColorStop(0, "rgba(255,255,255,0.28)");
        g.addColorStop(1, "rgba(255,255,255,0)");
        c.fillStyle = g;
        c.beginPath(); c.arc(4, -90, 95, 0, Math.PI * 2); c.fill();
        break;
      }

      case "striped_tent": {
        // Classic Thai night market striped awning tent
        c.fillStyle = "#78350f";
        c.fillRect(-118, -168, 12, 172);
        c.fillRect(106, -168, 12, 172);
        c.strokeRect(-118, -168, 12, 172);
        c.strokeRect(106, -168, 12, 172);
        // Striped tent roof
        const stripes = 6;
        const sw = 264 / stripes;
        for (let i = 0; i < stripes; i++) {
          c.fillStyle = i % 2 === 0 ? col : (acc || "#fef3c7");
          c.beginPath();
          c.moveTo(-132 + i * sw, -160);
          c.lineTo(-132 + (i + 1) * sw, -160);
          c.lineTo(-104 + (i + 1) * (208 / stripes), -238);
          c.lineTo(-104 + i * (208 / stripes), -238);
          c.closePath();
          c.fill(); c.stroke();
          // Scalloped flap
          c.beginPath();
          c.arc(-132 + i * sw + sw / 2, -160, sw / 2, 0, Math.PI);
          c.fill(); c.stroke();
        }
        // Hanging warm bulb inside tent
        c.strokeStyle = INK; c.lineWidth = 3;
        c.beginPath(); c.moveTo(0, -160); c.lineTo(0, -124); c.stroke();
        c.fillStyle = "rgba(253, 224, 71, 0.32)";
        c.beginPath(); c.arc(0, -114, 34, 0, Math.PI * 2); c.fill();
        c.fillStyle = "#fef08a";
        c.beginPath(); c.arc(0, -114, 11, 0, Math.PI * 2); c.fill(); c.stroke();
        if (label) {
          c.fillStyle = "#fffbeb";
          rr(c, -74, -214, 148, 36, 8); c.fill(); c.stroke();
          c.fillStyle = "#b91c1c";
          c.font = 'bold 20px "Leelawadee UI", "Tahoma", sans-serif';
          c.textAlign = "center";
          c.fillText(label.slice(0, 14), 0, -189);
        }
        break;
      }

      case "market_stall": {
        // Wooden Thai food/fruit cart + awning + food trays + sign
        c.fillStyle = "#92400e";
        rr(c, -110, -86, 220, 88, 8); c.fill(); c.stroke();
        c.fillStyle = "#d97706";
        c.fillRect(-116, -98, 232, 18); c.strokeRect(-116, -98, 232, 18);
        // Poles
        c.fillStyle = "#78350f";
        c.fillRect(-102, -206, 10, 110); c.strokeRect(-102, -206, 10, 110);
        c.fillRect(92, -206, 10, 110); c.strokeRect(92, -206, 10, 110);
        // Colorful food bowls / fruit mounds on counter
        const items = [[-66, "#ef4444"], [-22, "#facc15"], [22, "#22c55e"], [66, "#fb923c"]];
        for (const [ix, ic] of items) {
          c.fillStyle = ic;
          c.beginPath(); c.arc(ix, -108, 18, Math.PI, Math.PI * 2); c.fill(); c.stroke();
          c.fillStyle = "#e2e8f0";
          rr(c, ix - 20, -108, 40, 11, 4); c.fill(); c.stroke();
        }
        // Awning
        for (let i = 0; i < 6; i++) {
          c.fillStyle = i % 2 === 0 ? col : (acc || "#fff7ed");
          c.fillRect(-118 + i * 39.3, -238, 39.3, 38);
          c.strokeRect(-118 + i * 39.3, -238, 39.3, 38);
        }
        // Front price / shop sign
        c.fillStyle = "#fef9c3";
        rr(c, -74, -64, 148, 42, 8); c.fill(); c.stroke();
        c.fillStyle = "#991b1b";
        c.font = 'bold 22px "Leelawadee UI", "Tahoma", sans-serif';
        c.textAlign = "center";
        c.fillText((label || "สตรีทฟู้ด 40.-").slice(0, 14), 0, -35);
        break;
      }

      case "shophouse": {
        c.fillStyle = col;
        rr(c, -105, -310, 210, 314, 6); c.fill(); c.stroke();
        // Roof parapet
        c.fillStyle = shadeColor(col, -22);
        c.fillRect(-112, -324, 224, 22); c.strokeRect(-112, -324, 224, 22);
        // Shutter door
        c.fillStyle = "#94a3b8";
        c.fillRect(-76, -124, 152, 126); c.strokeRect(-76, -124, 152, 126);
        for (let sy = -108; sy < 0; sy += 16) {
          c.beginPath(); c.moveTo(-76, sy); c.lineTo(76, sy); c.stroke();
        }
        // 2nd floor glowing window
        c.fillStyle = acc || "#fde047";
        c.fillRect(-62, -264, 124, 78); c.strokeRect(-62, -264, 124, 78);
        c.beginPath(); c.moveTo(0, -264); c.lineTo(0, -186); c.moveTo(-62, -225); c.lineTo(62, -225); c.stroke();
        if (label) {
          c.fillStyle = "#fef3c7";
          rr(c, -66, -166, 132, 34, 6); c.fill(); c.stroke();
          c.fillStyle = "#b91c1c";
          c.font = 'bold 20px "Leelawadee UI", "Tahoma", sans-serif';
          c.textAlign = "center";
          c.fillText(label.slice(0, 12), 0, -142);
        }
        break;
      }

      case "house": {
        c.fillStyle = col;
        rr(c, -92, -148, 184, 150, 6); c.fill(); c.stroke();
        // Chimney
        c.fillStyle = shadeColor(acc, -20);
        c.fillRect(36, -234, 28, 60); c.strokeRect(36, -234, 28, 60);
        // Pitched roof
        c.fillStyle = acc;
        c.beginPath();
        c.moveTo(-114, -142); c.lineTo(0, -236); c.lineTo(114, -142);
        c.closePath(); c.fill(); c.stroke();
        // Door & Window
        c.fillStyle = "#78350f";
        rr(c, -56, -86, 44, 88, 6); c.fill(); c.stroke();
        c.fillStyle = "#fef08a";
        rr(c, 12, -98, 52, 50, 6); c.fill(); c.stroke();
        c.beginPath(); c.moveTo(38, -98); c.lineTo(38, -48); c.moveTo(12, -73); c.lineTo(64, -73); c.stroke();
        break;
      }

      case "pagoda": {
        // Thai Golden Chedi / Temple
        c.fillStyle = col || "#eab308";
        c.fillRect(-74, -44, 148, 46); c.strokeRect(-74, -44, 148, 46);
        c.fillRect(-54, -84, 108, 42); c.strokeRect(-54, -84, 108, 42);
        c.beginPath();
        c.moveTo(-46, -84);
        c.quadraticCurveTo(-48, -162, 0, -178);
        c.quadraticCurveTo(48, -162, 46, -84);
        c.closePath(); c.fill(); c.stroke();
        // Tiered Spire
        c.beginPath();
        c.moveTo(-18, -172); c.lineTo(0, -295); c.lineTo(18, -172);
        c.closePath(); c.fill(); c.stroke();
        break;
      }

      case "castle": {
        c.fillStyle = col;
        c.fillRect(-105, -170, 210, 172); c.strokeRect(-105, -170, 210, 172);
        // Side towers
        c.fillRect(-124, -230, 52, 232); c.strokeRect(-124, -230, 52, 232);
        c.fillRect(72, -230, 52, 232); c.strokeRect(72, -230, 52, 232);
        // Cone roofs
        c.fillStyle = acc;
        for (const tx of [-98, 98]) {
          c.beginPath(); c.moveTo(tx - 34, -230); c.lineTo(tx, -300); c.lineTo(tx + 34, -230); c.closePath(); c.fill(); c.stroke();
        }
        // Arched Gate
        c.fillStyle = "#451a03";
        c.beginPath(); c.arc(0, -56, 36, Math.PI, Math.PI * 2); c.lineTo(36, 2); c.lineTo(-36, 2); c.closePath(); c.fill(); c.stroke();
        break;
      }

      case "lamp_post": {
        c.fillStyle = col || "#334155";
        c.fillRect(-7, -280, 14, 282); c.strokeRect(-7, -280, 14, 282);
        rr(c, -22, -16, 44, 18, 6); c.fill(); c.stroke();
        c.beginPath(); c.moveTo(0, -276); c.lineTo(54, -276); c.lineTo(54, -258); c.stroke();
        // Light cone
        const lg = c.createLinearGradient(54, -252, 54, 0);
        lg.addColorStop(0, "rgba(254, 240, 138, 0.42)");
        lg.addColorStop(1, "rgba(254, 240, 138, 0)");
        c.fillStyle = lg;
        c.beginPath(); c.moveTo(36, -252); c.lineTo(72, -252); c.lineTo(148, 0); c.lineTo(-38, 0); c.closePath(); c.fill();
        c.fillStyle = acc || "#fef08a";
        c.beginPath(); c.arc(54, -252, 16, 0, Math.PI * 2); c.fill(); c.stroke();
        break;
      }

      case "lantern_string": {
        // Festive hanging bulbs/lanterns across top
        c.strokeStyle = INK; c.lineWidth = 3.5;
        c.beginPath(); c.moveTo(-260, -40); c.quadraticCurveTo(0, 35, 260, -40); c.stroke();
        const cols = [col, acc, "#fef08a", "#fb7185", "#38bdf8"];
        for (let i = 0; i < 7; i++) {
          const u = (i + 1) / 8;
          const lx = -260 + u * 520;
          const ly = -40 + 4 * 75 * u * (1 - u);
          const glow = 0.25 + 0.15 * Math.sin(t * 3 + i);
          c.fillStyle = `rgba(253, 224, 71, ${glow})`;
          c.beginPath(); c.arc(lx, ly + 18, 28, 0, Math.PI * 2); c.fill();
          c.fillStyle = cols[i % cols.length];
          c.beginPath(); c.arc(lx, ly + 18, 14, 0, Math.PI * 2); c.fill(); c.stroke();
        }
        break;
      }

      case "signpost":
      case "billboard": {
        c.fillStyle = "#78350f";
        c.fillRect(-10, -145, 20, 148); c.strokeRect(-10, -145, 20, 148);
        c.fillStyle = col || "#fef3c7";
        rr(c, -108, -192, 216, 78, 12); c.fill(); c.stroke();
        c.fillStyle = acc || "#1e293b";
        c.font = 'bold 26px "Leelawadee UI", "Tahoma", sans-serif';
        c.textAlign = "center";
        c.textBaseline = "middle";
        c.fillText((label || "ป้ายบอกทาง").slice(0, 16), 0, -153);
        c.textBaseline = "alphabetic";
        break;
      }

      case "cloud": {
        c.fillStyle = col || "#f8fafc";
        c.beginPath();
        c.arc(-44, 0, 32, 0, Math.PI * 2);
        c.arc(46, 2, 28, 0, Math.PI * 2);
        c.arc(0, -16, 42, 0, Math.PI * 2);
        c.fill();
        c.stroke();
        break;
      }

      case "ufo": {
        // Tractor beam pulse
        const beamA = 0.16 + 0.12 * Math.sin(t * 4);
        c.fillStyle = `rgba(103, 232, 249, ${beamA})`;
        c.beginPath(); c.moveTo(-36, 16); c.lineTo(36, 16); c.lineTo(92, 190); c.lineTo(-92, 190); c.closePath(); c.fill();
        // Glass dome
        c.fillStyle = "#bae6fd";
        c.beginPath(); c.arc(0, -12, 42, Math.PI, Math.PI * 2); c.fill(); c.stroke();
        // Metal saucer
        c.fillStyle = col || "#94a3b8";
        c.beginPath(); c.ellipse(0, 0, 92, 26, 0, 0, Math.PI * 2); c.fill(); c.stroke();
        for (let i = -2; i <= 2; i++) {
          c.fillStyle = (Math.floor(t * 6 + i) % 2 === 0) ? acc : "#fef08a";
          c.beginPath(); c.arc(i * 30, 2, 7, 0, Math.PI * 2); c.fill(); c.stroke();
        }
        break;
      }

      case "rocket": {
        // Animated exhaust flame
        const fl = 36 + Math.sin(t * 28) * 14;
        c.fillStyle = "#f97316";
        c.beginPath(); c.moveTo(-22, 40); c.lineTo(0, 40 + fl); c.lineTo(22, 40); c.closePath(); c.fill();
        c.fillStyle = "#fef08a";
        c.beginPath(); c.moveTo(-12, 40); c.lineTo(0, 40 + fl * 0.6); c.lineTo(12, 40); c.closePath(); c.fill();
        // Fins
        c.fillStyle = acc || "#ef4444";
        c.beginPath(); c.moveTo(-32, 0); c.lineTo(-60, 46); c.lineTo(-26, 42); c.closePath(); c.fill(); c.stroke();
        c.beginPath(); c.moveTo(32, 0); c.lineTo(60, 46); c.lineTo(26, 42); c.closePath(); c.fill(); c.stroke();
        // Body
        c.fillStyle = col || "#f8fafc";
        c.beginPath();
        c.moveTo(0, -110);
        c.quadraticCurveTo(42, -52, 34, 42);
        c.lineTo(-34, 42);
        c.quadraticCurveTo(-42, -52, 0, -110);
        c.closePath(); c.fill(); c.stroke();
        // Porthole
        c.fillStyle = "#38bdf8";
        c.beginPath(); c.arc(0, -28, 18, 0, Math.PI * 2); c.fill(); c.stroke();
        break;
      }

      case "planet_small": {
        c.fillStyle = col || "#c084fc";
        c.beginPath(); c.arc(0, 0, 48, 0, Math.PI * 2); c.fill(); c.stroke();
        c.strokeStyle = acc || "#f472b6";
        c.lineWidth = 8;
        c.beginPath(); c.ellipse(0, 0, 82, 18, -0.3, 0, Math.PI); c.stroke();
        break;
      }

      case "boat": {
        c.fillStyle = col || "#f8fafc";
        c.beginPath();
        c.moveTo(-110, -26); c.lineTo(110, -26); c.lineTo(82, 16); c.lineTo(-82, 16);
        c.closePath(); c.fill(); c.stroke();
        c.fillStyle = acc || "#2563eb";
        c.fillRect(-52, -74, 104, 48); c.strokeRect(-52, -74, 104, 48);
        c.fillStyle = "#bae6fd";
        c.fillRect(-34, -62, 28, 22); c.fillRect(6, -62, 28, 22);
        break;
      }

      case "car": {
        c.fillStyle = col || "#ef4444";
        rr(c, -96, -54, 192, 46, 14); c.fill(); c.stroke();
        c.beginPath();
        c.moveTo(-58, -54); c.lineTo(-36, -98); c.lineTo(42, -98); c.lineTo(66, -54);
        c.closePath(); c.fill(); c.stroke();
        c.fillStyle = "#bae6fd";
        c.fillRect(-32, -88, 30, 30); c.fillRect(6, -88, 32, 30);
        c.fillStyle = "#1e293b";
        c.beginPath(); c.arc(-52, -8, 22, 0, Math.PI * 2); c.arc(52, -8, 22, 0, Math.PI * 2); c.fill(); c.stroke();
        c.fillStyle = "#e2e8f0";
        c.beginPath(); c.arc(-52, -8, 9, 0, Math.PI * 2); c.arc(52, -8, 9, 0, Math.PI * 2); c.fill();
        break;
      }

      case "campfire": {
        // Crossed logs
        c.fillStyle = "#78350f";
        c.save(); c.rotate(0.24); rr(c, -56, -16, 112, 20, 8); c.fill(); c.stroke(); c.restore();
        c.save(); c.rotate(-0.24); rr(c, -56, -16, 112, 20, 8); c.fill(); c.stroke(); c.restore();
        // Flickering flames
        const flick = Math.sin(t * 16) * 8;
        c.fillStyle = "#f97316";
        c.beginPath();
        c.moveTo(-36, -12);
        c.quadraticCurveTo(-40, -68, 0 + flick * 0.4, -108 - flick);
        c.quadraticCurveTo(40, -68, 36, -12);
        c.closePath(); c.fill(); c.stroke();
        c.fillStyle = "#fef08a";
        c.beginPath();
        c.moveTo(-18, -12);
        c.quadraticCurveTo(-16, -46, 0 - flick * 0.3, -68);
        c.quadraticCurveTo(16, -46, 18, -12);
        c.closePath(); c.fill();
        break;
      }

      case "pot_steam": {
        // Animated steam puffs
        c.fillStyle = "rgba(255,255,255,0.75)";
        for (let i = 0; i < 4; i++) {
          const ph = (t * 0.6 + i * 0.25) % 1;
          c.beginPath();
          c.arc(-18 + i * 14 + Math.sin(t * 3 + i) * 8, -90 - ph * 64, 14 + ph * 12, 0, Math.PI * 2);
          c.fill();
        }
        c.fillStyle = col || "#94a3b8";
        rr(c, -56, -86, 112, 88, 12); c.fill(); c.stroke();
        c.fillStyle = shadeColor(col || "#94a3b8", -20);
        c.fillRect(-62, -96, 124, 14); c.strokeRect(-62, -96, 124, 14);
        break;
      }

      case "table": {
        c.fillStyle = col || "#92400e";
        c.fillRect(-94, -82, 14, 84); c.strokeRect(-94, -82, 14, 84);
        c.fillRect(80, -82, 14, 84); c.strokeRect(80, -82, 14, 84);
        c.fillStyle = acc || "#b45309";
        rr(c, -112, -98, 224, 22, 6); c.fill(); c.stroke();
        break;
      }

      case "bookshelf": {
        c.fillStyle = col || "#78350f";
        rr(c, -86, -240, 172, 242, 8); c.fill(); c.stroke();
        const bookCols = ["#ef4444", "#3b82f6", "#10b981", "#f59e0b", "#a855f7", "#ec4899"];
        for (let r = 0; r < 3; r++) {
          const sy = -180 + r * 72;
          c.fillStyle = "#451a03";
          c.fillRect(-76, sy, 152, 10);
          for (let b = 0; b < 7; b++) {
            c.fillStyle = bookCols[(r * 5 + b) % bookCols.length];
            c.fillRect(-70 + b * 20, sy - 46, 17, 46);
            c.strokeRect(-70 + b * 20, sy - 46, 17, 46);
          }
        }
        break;
      }

      case "window_frame": {
        c.fillStyle = acc || "#38bdf8";
        rr(c, -82, -104, 164, 156, 8); c.fill(); c.stroke();
        c.strokeStyle = col || "#f8fafc";
        c.lineWidth = 10;
        c.strokeRect(-82, -104, 164, 156);
        c.beginPath(); c.moveTo(0, -104); c.lineTo(0, 52); c.moveTo(-82, -26); c.lineTo(82, -26); c.stroke();
        break;
      }

      case "bench": {
        c.fillStyle = col || "#92400e";
        rr(c, -86, -78, 172, 24, 6); c.fill(); c.stroke();
        rr(c, -92, -46, 184, 18, 6); c.fill(); c.stroke();
        c.fillStyle = "#334155";
        c.fillRect(-72, -32, 12, 34); c.fillRect(60, -32, 12, 34);
        break;
      }

      case "flower": {
        c.strokeStyle = "#16a34a"; c.lineWidth = 7;
        c.beginPath(); c.moveTo(0, 4); c.quadraticCurveTo(8, -28, 0, -56); c.stroke();
        c.strokeStyle = INK; c.lineWidth = 3;
        c.fillStyle = col || "#f472b6";
        for (let p = 0; p < 5; p++) {
          const a = (p / 5) * Math.PI * 2;
          c.beginPath(); c.arc(Math.cos(a) * 16, -60 + Math.sin(a) * 16, 12, 0, Math.PI * 2); c.fill(); c.stroke();
        }
        c.fillStyle = acc || "#facc15";
        c.beginPath(); c.arc(0, -60, 10, 0, Math.PI * 2); c.fill(); c.stroke();
        break;
      }

      case "cactus": {
        c.fillStyle = col || "#15803d";
        rr(c, -20, -165, 40, 168, 20); c.fill(); c.stroke();
        rr(c, -64, -124, 48, 26, 12); c.fill(); c.stroke();
        rr(c, -64, -158, 26, 56, 12); c.fill(); c.stroke();
        rr(c, 16, -104, 48, 26, 12); c.fill(); c.stroke();
        rr(c, 38, -142, 26, 62, 12); c.fill(); c.stroke();
        break;
      }

      case "coral": {
        c.strokeStyle = col || "#fb7185";
        c.lineWidth = 18;
        c.beginPath();
        c.moveTo(0, 4); c.lineTo(0, -96);
        c.moveTo(0, -40); c.lineTo(-42, -88);
        c.moveTo(0, -58); c.lineTo(44, -104);
        c.stroke();
        break;
      }

      case "iceberg": {
        c.fillStyle = col || "#bae6fd";
        c.beginPath();
        c.moveTo(-98, 4); c.lineTo(-54, -112); c.lineTo(-6, -162); c.lineTo(48, -94); c.lineTo(94, 4);
        c.closePath(); c.fill(); c.stroke();
        c.fillStyle = "#e0f2fe";
        c.beginPath(); c.moveTo(-54, -112); c.lineTo(-6, -162); c.lineTo(8, 4); c.lineTo(-98, 4); c.closePath(); c.fill();
        break;
      }

      case "alien_plant": {
        c.strokeStyle = col || "#a855f7"; c.lineWidth = 12;
        c.beginPath(); c.moveTo(0, 4); c.bezierCurveTo(-40, -60, 40, -110, 0, -155); c.stroke();
        c.fillStyle = acc || "#2dd4bf";
        c.strokeStyle = INK; c.lineWidth = 3.5;
        c.beginPath(); c.arc(0, -160, 26, 0, Math.PI * 2); c.fill(); c.stroke();
        break;
      }

      default: {
        // Fallback cute rock/box
        c.fillStyle = col;
        rr(c, -40, -80, 80, 82, 14); c.fill(); c.stroke();
        break;
      }
    }

    c.restore();
  }

  // =========================================================================
  // 6. MAIN VECTOR BLUEPRINT SCENE COMPOSITOR
  // =========================================================================
  function drawVectorBlueprint(c, W, H, t, state) {
    const bp = (state.scene && state.scene.blueprint) || {};
    const sky = bp.sky || { top: "#1e293b", bottom: "#3b527a" };

    // 1. Flat Gradient Sky
    const sg = c.createLinearGradient(0, 0, 0, H);
    sg.addColorStop(0, sky.top || "#1e293b");
    sg.addColorStop(1, sky.bottom || "#3b527a");
    c.fillStyle = sg;
    c.fillRect(0, 0, W, H);

    // 2. Celestial Body
    drawCelestial(c, W, H, t, bp.celestial);

    // 3. Layered Horizon Silhouettes (back to front)
    const hills = Array.isArray(bp.backdrop_hills) ? bp.backdrop_hills : [];
    for (let i = 0; i < hills.length; i++) {
      drawBackdropLayer(c, W, H, t, hills[i], i);
    }

    // 4. Ground Plane
    drawGround(c, W, H, t, bp.ground || { type: "grass", y: 0.72, color: "#365314", accent_color: "#4d7c0f" });

    // 5. Modular 2D Cutout Props (sorted by y so closer props naturally overlap farther props)
    const elements = Array.isArray(bp.elements) ? [...bp.elements] : [];
    elements.sort((a, b) => (Number(a.y) || 0.7) - (Number(b.y) || 0.7));
    for (let i = 0; i < elements.length; i++) {
      drawElement(c, W, H, t, elements[i], i);
    }

    // 6. Optional Soft Color Tint / Mood Light
    const lighting = bp.lighting || {};
    if (lighting.tint && lighting.tint !== "none") {
      const tintMap = {
        warm_glow: "rgba(251, 146, 60, 0.14)",
        moonlight: "rgba(96, 165, 250, 0.14)",
        neon_purple: "rgba(192, 132, 252, 0.14)",
        sunset: "rgba(244, 63, 94, 0.14)",
      };
      if (tintMap[lighting.tint]) {
        c.fillStyle = tintMap[lighting.tint];
        c.fillRect(0, 0, W, H);
      }
    }
  }

  // =========================================================================
  // 7. ANIMATED ATMOSPHERIC OVERLAY EFFECTS
  // =========================================================================
  function drawOverlayEffects(c, W, H, t, effectsSet) {
    if (effectsSet.has("fog") || effectsSet.has("mist")) {
      c.save();
      for (let i = 0; i < 6; i++) {
        const fx = ((i * (W * 0.34) + t * (22 + (i % 3) * 10)) % (W + 520)) - 260;
        const fy = H * (0.72 + (i % 3) * 0.08) + Math.sin(t * 0.8 + i) * 16;
        const grad = c.createRadialGradient(fx, fy, 10, fx, fy, 260);
        grad.addColorStop(0, "rgba(226, 232, 240, 0.20)");
        grad.addColorStop(1, "rgba(226, 232, 240, 0)");
        c.fillStyle = grad;
        c.beginPath(); c.ellipse(fx, fy, 300, 90, 0, 0, Math.PI * 2); c.fill();
      }
      c.restore();
    }

    if (effectsSet.has("fireflies") || effectsSet.has("sparkles")) {
      c.save();
      const isWarm = effectsSet.has("fireflies");
      for (let i = 0; i < 22; i++) {
        const fx = ((i * 173 + Math.sin(t * 0.7 + i * 1.3) * 60) % W + W) % W;
        const fy = ((i * 97 - t * (14 + (i % 4) * 6)) % H + H) % H;
        const glow = 0.25 + 0.75 * Math.abs(Math.sin(t * 2.4 + i));
        const r = 3 + (i % 3) * 2.0;
        const rg = c.createRadialGradient(fx, fy, 0, fx, fy, r * 3.8);
        rg.addColorStop(0, isWarm ? `rgba(254, 240, 138, ${glow})` : `rgba(125, 211, 252, ${glow})`);
        rg.addColorStop(1, "rgba(255, 255, 255, 0)");
        c.fillStyle = rg;
        c.beginPath(); c.arc(fx, fy, r * 3.8, 0, Math.PI * 2); c.fill();
      }
      c.restore();
    }

    if (effectsSet.has("stars")) {
      c.save();
      for (let s = 1; s <= 56; s++) {
        const sx = hash01(s * 1.13) * W;
        const sy = hash01(s * 2.71 + 19.3) * (H * 0.62);
        const a = 0.22 + 0.78 * Math.abs(Math.sin(t * (1.8 + hash01(s) * 2.4) + s * 1.7));
        const r = 1.1 + hash01(s * 3.9) * 2.1;
        c.fillStyle = `rgba(240, 249, 255, ${a})`;
        c.beginPath(); c.arc(sx, sy, r, 0, Math.PI * 2); c.fill();
      }
      const stPhase = (t * 0.36) % 1;
      const stX = W * 0.86 - stPhase * W * 0.68;
      const stY = H * 0.08 + stPhase * H * 0.24;
      const stAlpha = Math.sin(stPhase * Math.PI);
      const stGrad = c.createLinearGradient(stX, stY, stX + 110, stY - 42);
      stGrad.addColorStop(0, `rgba(224, 242, 254, ${stAlpha * 0.95})`);
      stGrad.addColorStop(1, "rgba(186, 230, 253, 0)");
      c.strokeStyle = stGrad;
      c.lineWidth = 3;
      c.lineCap = "round";
      c.beginPath(); c.moveTo(stX, stY); c.lineTo(stX + 110, stY - 42); c.stroke();
      c.restore();
    }

    if (effectsSet.has("snow")) {
      c.save();
      c.fillStyle = "rgba(255, 255, 255, 0.78)";
      for (let i = 0; i < 55; i++) {
        const sx = ((i * 139 + Math.sin(t * 1.3 + i) * 40) % W + W) % W;
        const sy = ((i * 67 + t * (65 + (i % 4) * 20)) % (H + 40)) - 20;
        c.beginPath(); c.arc(sx, sy, 2.5 + (i % 4), 0, Math.PI * 2); c.fill();
      }
      c.restore();
    }

    if (effectsSet.has("steam")) {
      c.save();
      for (let i = 0; i < 9; i++) {
        const ph = (t * 0.45 + i * 0.13) % 1;
        const sx = W * (0.15 + ((i * 0.19) % 0.72)) + Math.sin(t * 1.8 + i) * 22;
        const sy = H * 0.88 - ph * H * 0.36;
        c.fillStyle = `rgba(248, 250, 252, ${(1 - ph) * 0.22})`;
        c.beginPath(); c.arc(sx, sy, 16 + ph * 38, 0, Math.PI * 2); c.fill();
      }
      c.restore();
    }

    if (effectsSet.has("spotlight") || effectsSet.has("sunbeams")) {
      c.save();
      const beamX = W * 0.34;
      const g = c.createLinearGradient(beamX, 0, beamX + W * 0.15, H);
      g.addColorStop(0, "rgba(254, 243, 199, 0.26)");
      g.addColorStop(0.6, "rgba(254, 243, 199, 0.08)");
      g.addColorStop(1, "rgba(254, 243, 199, 0)");
      c.fillStyle = g;
      c.beginPath();
      c.moveTo(beamX - W * 0.08, 0);
      c.lineTo(beamX + W * 0.09, 0);
      c.lineTo(beamX + W * 0.32, H);
      c.lineTo(beamX - W * 0.18, H);
      c.closePath();
      c.fill();
      c.restore();
    }
  }

  return {
    draw(tpl, c, W, H, t, state) {
      if (tpl === "portrait_card") {
        drawPortraitCard(c, W, H, t, state);
        return true;
      }
      if (tpl === "vector_blueprint" || (state.scene && state.scene.blueprint)) {
        drawVectorBlueprint(c, W, H, t, state);
        return true;
      }
      return false;
    },
    drawVectorBlueprint,
    drawOverlayEffects,
  };
})();
