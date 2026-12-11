/**
 * Focus Buddy (Option A) — Core Articulated Paper-Mascot Rig
 * Reusable across all projects. Supports custom palette overrides.
 */
(function (global) {
  const TAU = Math.PI * 2;

  const DEFAULT_PALETTE = {
    paper: "#FFFCF3",
    paperShade: "#EAE4CC",
    cream: "#F4F1DE",
    ink: "#202D2B",
    inkMuted: "#556B68",
    terracotta: "#C8553D",
    terracottaDark: "#9E3E29",
    cheek: "#E07A5F",
    amber: "#E9C46A",
    sage: "#6FA38D",
    bgDark: "#1D2826",
  };

  function hash(n) {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return s - Math.floor(s);
  }

  function boil(t, id, amp = 1.2) {
    const frame = Math.floor(t * 12);
    return (hash(frame * 17.3 + id * 43.1) - 0.5) * 2 * amp;
  }

  function lerp(a, b, p) {
    return a + (b - a) * p;
  }

  function lerpArm(a, b, p) {
    return {
      cx: lerp(a.cx, b.cx, p),
      cy: lerp(a.cy, b.cy, p),
      ex: lerp(a.ex, b.ex, p),
      ey: lerp(a.ey, b.ey, p),
      rot: lerp(a.rot, b.rot, p),
    };
  }

  function takeSquash(t, at, dur = 0.36, amp = 0.14) {
    const dt = t - at;
    if (dt < 0 || dt > dur) return { sx: 1, sy: 1 };
    const u = dt / dur;
    const wave = Math.sin(u * Math.PI * 2) * (1 - u);
    return {
      sx: 1 + wave * amp,
      sy: 1 - wave * amp,
    };
  }

  function drawCurvedArm(ctx, sx, sy, cx, cy, ex, ey, handAngle, t, seedId, PAL, handStyle = "paper") {
    ctx.save();
    ctx.strokeStyle = PAL.ink;
    ctx.lineWidth = 9.5;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.quadraticCurveTo(cx + boil(t, seedId, 1.0), cy + boil(t, seedId + 1, 1.0), ex, ey);
    ctx.stroke();

    ctx.translate(ex, ey);
    ctx.rotate(handAngle);
    if (handStyle === "terracotta") {
      // Legacy fallback only when explicitly requested
      ctx.fillStyle = PAL.terracotta;
      ctx.strokeStyle = PAL.ink;
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.ellipse(0, 0, 17, 13.5, 0, 0, TAU);
      ctx.fill();
      ctx.stroke();
    } else {
      // Refined minimalist paper-cutout hand (no boxing glove)
      ctx.fillStyle = PAL.paper;
      ctx.strokeStyle = PAL.ink;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.ellipse(0, 0, 11.5, 9.5, 0, 0, TAU);
      ctx.fill();
      ctx.stroke();

      // Delicate inner thumb silhouette
      ctx.fillStyle = PAL.paperShade;
      ctx.beginPath();
      ctx.ellipse(-4.5, -7.2, 4.6, 3.4, -0.45, 0, TAU);
      ctx.fill();
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawJungGlasses(ctx, fx, fy, mood, t, opts, PAL) {
    const lensR = 18.5;
    const lx = fx - 25;
    const rx = fx + 25;
    let gy = fy + 1;
    let gTilt = 0;

    if (mood === "tired") {
      gy += 6.5;
      gTilt = -0.045;
    } else if (mood === "anxious") {
      gy += 2.5;
      gTilt = -0.065 + Math.sin(t * 11) * 0.015;
    } else if (mood === "distracted") {
      gTilt = 0.03;
    }
    if (typeof opts.glassesSlip === "number") gy += opts.glassesSlip;
    if (typeof opts.glassesTilt === "number") gTilt += opts.glassesTilt;

    ctx.save();
    ctx.translate(fx, gy);
    ctx.rotate(gTilt);
    ctx.translate(-fx, -gy);

    // Subtle cool mineral-glass tint + animated intellectual sheen
    const hasGlint = mood === "determined" || mood === "deep_focus" || opts.glassesGlint;
    [lx, rx].forEach((cx) => {
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, gy, lensR - 1, 0, TAU);
      ctx.fillStyle = mood === "deep_focus" || mood === "determined"
        ? "rgba(232, 245, 242, 0.24)"
        : "rgba(255, 253, 248, 0.14)";
      ctx.fill();

      ctx.clip();
      const shift = hasGlint ? Math.sin(t * 2.2) * 8 : -2;
      ctx.fillStyle = hasGlint ? "rgba(255, 255, 255, 0.42)" : "rgba(255, 255, 255, 0.22)";
      ctx.beginPath();
      ctx.moveTo(cx - 12 + shift, gy - lensR);
      ctx.lineTo(cx - 4 + shift, gy - lensR);
      ctx.lineTo(cx - 16 + shift, gy + lensR);
      ctx.lineTo(cx - 24 + shift, gy + lensR);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    });

    // Thin intellectual wire rims (Jung round glasses)
    ctx.strokeStyle = PAL.ink;
    ctx.lineWidth = 2.8;
    ctx.lineCap = "round";
    [lx, rx].forEach((cx) => {
      ctx.beginPath();
      ctx.arc(cx, gy, lensR, 0, TAU);
      ctx.stroke();
    });

    // Curved saddle bridge
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(lx + lensR - 0.5, gy - 1);
    ctx.quadraticCurveTo(fx, gy - 6.5, rx - lensR + 0.5, gy - 1);
    ctx.stroke();

    // Outer temple endpieces with tiny antique-brass rivets
    ctx.lineWidth = 2.8;
    ctx.beginPath();
    ctx.moveTo(lx - lensR, gy - 1);
    ctx.lineTo(lx - lensR - 5.5, gy - 2);
    ctx.moveTo(rx + lensR, gy - 1);
    ctx.lineTo(rx + lensR + 5.5, gy - 2);
    ctx.stroke();

    ctx.fillStyle = PAL.amber;
    ctx.beginPath();
    ctx.arc(lx - lensR - 2.5, gy - 1.5, 1.7, 0, TAU);
    ctx.arc(rx + lensR + 2.5, gy - 1.5, 1.7, 0, TAU);
    ctx.fill();

    ctx.restore();
  }

  function drawLeg(ctx, lx, ly, angle, kickY, t, seedId, PAL) {
    ctx.save();
    ctx.translate(lx, ly + kickY);
    ctx.rotate(angle);
    ctx.strokeStyle = PAL.ink;
    ctx.lineWidth = 10;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(boil(t, seedId, 0.8), 26);
    ctx.stroke();
    ctx.fillStyle = PAL.ink;
    ctx.beginPath();
    ctx.ellipse(6, 28, 13, 7, 0, 0, TAU);
    ctx.fill();
    ctx.restore();
  }

  function drawBuddy(ctx, t, opts = {}) {
    const PAL = opts.palette ? { ...DEFAULT_PALETTE, ...opts.palette } : DEFAULT_PALETTE;
    const {
      x = 0,
      y = 0,
      scale = 1,
      mood = "calm_happy",
      tilt = 0,
      squashX = 1,
      squashY = 1,
      lookX = 0,
      lookY = 0,
      runPhase = 0,
      facing = 1,
      leftArm = { cx: -102, cy: -52, ex: -115, ey: -18, rot: 0.4 },
      rightArm = { cx: 102, cy: -52, ex: 115, ey: -18, rot: -0.4 },
      showBookmark = true,
      showShadow = true,
      boilAmp = 1.2,
      glasses = true,
      handStyle = "paper",
    } = opts;

    const blinkT = (t + 0.6) % 3.5;
    const blink = blinkT < 0.13 ? Math.abs(Math.cos((blinkT / 0.13) * Math.PI)) : 1;
    const breath = Math.sin(t * 2.4) * 2.5;

    ctx.save();
    ctx.translate(x, y + breath);
    ctx.scale(scale * facing, scale);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);

    if (showShadow) {
      ctx.fillStyle = "rgba(20, 28, 26, 0.18)";
      ctx.beginPath();
      ctx.ellipse(0, 34, 62, 12, 0, 0, TAU);
      ctx.fill();
    }

    const legL = runPhase ? Math.sin(runPhase) * 0.55 : 0;
    const legR = runPhase ? -Math.sin(runPhase) * 0.55 : 0;
    const kickL = runPhase ? Math.max(0, -Math.cos(runPhase)) * -10 : 0;
    const kickR = runPhase ? Math.max(0, Math.cos(runPhase)) * -10 : 0;
    drawLeg(ctx, -28, -4, legL, kickL, t, 10, PAL);
    drawLeg(ctx, 28, -4, legR, kickR, t, 11, PAL);

    drawCurvedArm(ctx, -68, -72, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL, handStyle);

    if (showBookmark) {
      let tabAngle = -0.15;
      if (mood === "distracted" || mood === "anxious") tabAngle = -0.45 + Math.sin(t * 10) * 0.08;
      if (mood === "tired") tabAngle = -0.68;
      if (mood === "determined") tabAngle = 0.05;
      ctx.save();
      ctx.translate(-34, -172);
      ctx.rotate(tabAngle);
      ctx.fillStyle = PAL.terracotta;
      ctx.strokeStyle = PAL.ink;
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.moveTo(-11, 8);
      ctx.lineTo(-11, -34);
      ctx.lineTo(0, -24);
      ctx.lineTo(11, -34);
      ctx.lineTo(11, 8);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    const bw = 152;
    const bh = 170;
    const left = -bw / 2;
    const top = -bh;
    const fold = 34;
    const bx = (id) => boil(t, id, boilAmp);

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(left + 22 + bx(1), top + bx(2));
    ctx.lineTo(bw / 2 - fold + bx(3), top + bx(4));
    ctx.lineTo(bw / 2 + bx(5), top + fold + bx(6));
    ctx.lineTo(bw / 2 + bx(7), -22 + bx(8));
    ctx.quadraticCurveTo(bw / 2, 0, bw / 2 - 22, 0);
    ctx.lineTo(left + 22, 0);
    ctx.quadraticCurveTo(left, 0, left, -22);
    ctx.lineTo(left + bx(9), top + 22 + bx(10));
    ctx.quadraticCurveTo(left, top, left + 22, top);
    ctx.closePath();

    ctx.fillStyle = PAL.paper;
    ctx.fill();

    ctx.save();
    ctx.clip();
    ctx.fillStyle = PAL.paperShade;
    ctx.fillRect(left, -18, bw, 22);
    ctx.fillRect(left, top, 12, bh);
    ctx.restore();

    ctx.strokeStyle = PAL.ink;
    ctx.lineWidth = 4;
    ctx.lineJoin = "round";
    ctx.stroke();

    ctx.fillStyle = PAL.paperShade;
    ctx.beginPath();
    ctx.moveTo(bw / 2 - fold + bx(3), top + bx(4));
    ctx.lineTo(bw / 2 - fold + 4, top + fold - 4);
    ctx.lineTo(bw / 2 + bx(5), top + fold + bx(6));
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    const fx = lookX * 9;
    const fy = -92 + lookY * 7;

    if (mood === "calm_happy" || mood === "deep_focus") {
      ctx.fillStyle = "rgba(224, 122, 95, 0.35)";
      ctx.beginPath();
      ctx.ellipse(fx - 38, fy + 20, 12, 7, 0, 0, TAU);
      ctx.ellipse(fx + 38, fy + 20, 12, 7, 0, 0, TAU);
      ctx.fill();
    }

    [-25, 25].forEach((ex, idx) => {
      const cx = fx + ex;
      const cy = fy;

      if (mood === "calm_happy") {
        ctx.strokeStyle = PAL.ink;
        ctx.lineWidth = 4.5;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(cx, cy + 4, 11, Math.PI * 1.12, Math.PI * 1.88);
        ctx.stroke();
      } else if (mood === "distracted") {
        const r = idx === 0 ? 12.5 : 11;
        ctx.fillStyle = "#FFF";
        ctx.strokeStyle = PAL.ink;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, TAU);
        ctx.fill();
        ctx.stroke();
        const a = t * 5 + idx * 2;
        ctx.fillStyle = PAL.ink;
        ctx.beginPath();
        ctx.arc(cx + Math.cos(a) * 3.5, cy + Math.sin(a) * 3.5, 4.8, 0, TAU);
        ctx.fill();
      } else if (mood === "tired") {
        ctx.fillStyle = PAL.ink;
        ctx.beginPath();
        ctx.ellipse(cx, cy + 3, 10, 4.5, 0, 0, TAU);
        ctx.fill();
        ctx.strokeStyle = PAL.ink;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(cx - 12, cy - 2);
        ctx.lineTo(cx + 12, cy - 1);
        ctx.stroke();
      } else {
        const rx = mood === "anxious" ? 11.5 : 9.5;
        const ry = (mood === "anxious" ? 14.5 : 12.5) * blink;
        ctx.fillStyle = PAL.ink;
        ctx.beginPath();
        ctx.ellipse(cx, cy, rx, Math.max(2, ry), 0, 0, TAU);
        ctx.fill();
        if (blink > 0.45) {
          ctx.fillStyle = "#FFF";
          ctx.beginPath();
          ctx.arc(cx - 2.5 + lookX * 2, cy - 4 + lookY * 2, 3.2, 0, TAU);
          ctx.fill();
        }
        ctx.strokeStyle = PAL.ink;
        ctx.lineWidth = 4;
        ctx.lineCap = "round";
        ctx.beginPath();
        if (mood === "determined") {
          const dir = idx === 0 ? 1 : -1;
          ctx.moveTo(cx - 12, cy - 16 - dir * 4);
          ctx.lineTo(cx + 12, cy - 16 + dir * 4);
        } else if (mood === "anxious") {
          const dir = idx === 0 ? -1 : 1;
          ctx.moveTo(cx - 11, cy - 19 - dir * 4);
          ctx.lineTo(cx + 11, cy - 19 + dir * 4);
        } else if (mood === "deep_focus") {
          ctx.moveTo(cx - 11, cy - 16);
          ctx.lineTo(cx + 11, cy - 16);
        }
        ctx.stroke();
      }
    });

    ctx.strokeStyle = PAL.ink;
    ctx.lineWidth = 4;
    ctx.lineCap = "round";
    ctx.beginPath();
    if (mood === "calm_happy") {
      ctx.arc(fx, fy + 20, 12, 0.15 * Math.PI, 0.85 * Math.PI);
    } else if (mood === "distracted") {
      ctx.moveTo(fx - 14, fy + 26);
      ctx.quadraticCurveTo(fx - 7, fy + 20, fx, fy + 26);
      ctx.quadraticCurveTo(fx + 7, fy + 32, fx + 14, fy + 26);
    } else if (mood === "anxious") {
      ctx.ellipse(fx, fy + 27, 8, 10, 0, 0, TAU);
    } else if (mood === "determined") {
      ctx.moveTo(fx - 12, fy + 25);
      ctx.quadraticCurveTo(fx, fy + 21, fx + 12, fy + 25);
    } else if (mood === "tired") {
      ctx.moveTo(fx - 10, fy + 27);
      ctx.lineTo(fx + 10, fy + 27);
    } else if (mood === "deep_focus") {
      ctx.moveTo(fx - 9, fy + 24);
      ctx.quadraticCurveTo(fx, fy + 28, fx + 9, fy + 24);
    }
    ctx.stroke();

    if (glasses) {
      drawJungGlasses(ctx, fx, fy, mood, t, opts, PAL);
    }

    if (mood === "anxious" || mood === "distracted") {
      ctx.fillStyle = "#8ECAE6";
      ctx.strokeStyle = PAL.ink;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(-64, -124);
      ctx.quadraticCurveTo(-72, -108, -64, -104);
      ctx.quadraticCurveTo(-56, -108, -64, -124);
      ctx.fill();
      ctx.stroke();
    }

    drawCurvedArm(ctx, 68, -72, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL, handStyle);

    ctx.restore();
  }

  function drawBuddyTopDown(ctx, t, opts = {}) {
    const PAL = opts.palette ? { ...DEFAULT_PALETTE, ...opts.palette } : DEFAULT_PALETTE;
    const { x = 960, y = 820, scale = 1, rot = 0, leftReach = 0, rightReach = 0, handStyle = "paper" } = opts;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.scale(scale, scale);

    drawCurvedArm(ctx, -64, -30, -90, -85 - leftReach * 60, -70, -135 - leftReach * 110, 0.2, t, 41, PAL, handStyle);
    drawCurvedArm(ctx, 64, -30, 90, -85 - rightReach * 60, 70, -135 - rightReach * 110, -0.2, t, 42, PAL, handStyle);

    ctx.fillStyle = PAL.paper;
    ctx.strokeStyle = PAL.ink;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.roundRect(-78, -55, 156, 110, 28);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = PAL.terracotta;
    ctx.beginPath();
    ctx.roundRect(-42, -32, 22, 34, 6);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = PAL.paperShade;
    ctx.beginPath();
    ctx.moveTo(42, -55);
    ctx.lineTo(78, -55);
    ctx.lineTo(78, -20);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.restore();
  }

  global.FocusRig = {
    PALETTE: DEFAULT_PALETTE,
    drawBuddy,
    drawBuddyTopDown,
    boil,
    lerpArm,
    takeSquash,
  };
})(window);
