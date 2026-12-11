/**
 * Yohaku-kun (余白くん) — CH02 Finance Matte Clay Mascot Rig (v2.0 · 3-View Turnaround)
 * Supports `view: "front" | "side" | "back"` and `facing: 1 | -1` for physically grounded motion.
 */
(function (global) {
  const TAU = Math.PI * 2;

  const DEFAULT_PALETTE = {
    bodyHi: "#FAD06C",
    bodyMid: "#E5A00D",
    bodySh: "#B57306",
    bodyRim: "rgba(255, 240, 196, 0.55)",
    bellyHi: "#FFFDF7",
    bellyMid: "#F5EFE2",
    bellySh: "#DCD2BE",
    ink: "#141210",
    inkSoft: "#2E2A26",
    crimson: "#C82333",
    crimsonDark: "#941622",
    cheek: "rgba(224, 108, 92, 0.34)",
    glasses: "#23201C",
    paper: "#FAF7F0",
    paperShade: "#E8E0D0",
  };

  function hash(n) {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return s - Math.floor(s);
  }

  function boil(t, id, amp = 0.4) {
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
    return { sx: 1 + wave * amp, sy: 1 - wave * amp };
  }

  function makeClayGrad(ctx, cx, cy, r, hi, mid, sh) {
    const g = ctx.createRadialGradient(
      cx - r * 0.34,
      cy - r * 0.36,
      Math.max(1, r * 0.08),
      cx + r * 0.1,
      cy + r * 0.15,
      Math.max(2, r * 1.15)
    );
    g.addColorStop(0, hi);
    g.addColorStop(0.56, mid);
    g.addColorStop(1, sh);
    return g;
  }

  function drawClayArm(ctx, sx, sy, cx, cy, ex, ey, handAngle, t, seedId, PAL, isFar = false) {
    ctx.save();
    if (isFar) ctx.globalAlpha = 0.94;
    const ao = ctx.createRadialGradient(sx, sy, 2, sx, sy, 20);
    ao.addColorStop(0, "rgba(110, 65, 5, 0.22)");
    ao.addColorStop(1, "rgba(110, 65, 5, 0)");
    ctx.fillStyle = ao;
    ctx.beginPath();
    ctx.arc(sx, sy, 20, 0, TAU);
    ctx.fill();

    const bx = boil(t, seedId, 0.38);
    const by = boil(t, seedId + 1, 0.38);

    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    ctx.strokeStyle = PAL.bodySh;
    ctx.lineWidth = 21;
    ctx.beginPath();
    ctx.moveTo(sx + 1.5, sy + 2.5);
    ctx.quadraticCurveTo(cx + bx + 1.5, cy + by + 2.5, ex + 1, ey + 2);
    ctx.stroke();

    ctx.strokeStyle = isFar ? PAL.bodySh : PAL.bodyMid;
    ctx.lineWidth = 19;
    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.quadraticCurveTo(cx + bx, cy + by, ex, ey);
    ctx.stroke();

    if (!isFar) {
      ctx.save();
      ctx.globalAlpha = 0.62;
      ctx.strokeStyle = PAL.bodyHi;
      ctx.lineWidth = 8.5;
      ctx.beginPath();
      ctx.moveTo(sx - 2.5, sy - 3);
      ctx.quadraticCurveTo(cx + bx - 2.5, cy + by - 3, ex - 2, ey - 2.5);
      ctx.stroke();
      ctx.restore();
    }

    ctx.translate(ex, ey);
    ctx.rotate(handAngle);
    ctx.fillStyle = makeClayGrad(
      ctx,
      0,
      0,
      15,
      isFar ? PAL.bodyMid : PAL.bodyHi,
      isFar ? PAL.bodySh : PAL.bodyMid,
      PAL.bodySh
    );
    ctx.beginPath();
    ctx.ellipse(0, 0, 14, 12, 0, 0, TAU);
    ctx.fill();
    ctx.restore();
  }

  function drawClayFoot(ctx, fx, fy, kickY, angle, PAL, sideMode = false, isFar = false) {
    ctx.save();
    ctx.translate(fx, fy + kickY);
    ctx.rotate(angle);
    ctx.fillStyle = makeClayGrad(
      ctx,
      0,
      0,
      25,
      isFar ? PAL.bodyMid : PAL.bodyHi,
      isFar ? PAL.bodySh : PAL.bodyMid,
      PAL.bodySh
    );
    ctx.beginPath();
    if (sideMode) {
      // Forward-pointing shoe/foot silhouette shifted forward (+x is facing direction)
      ctx.ellipse(6, 0, 24, 13, 0, 0, TAU);
    } else {
      ctx.ellipse(0, 0, 21, 13, 0, 0, TAU);
    }
    ctx.fill();
    ctx.fillStyle = "rgba(95, 55, 4, 0.16)";
    ctx.beginPath();
    ctx.ellipse(sideMode ? 5 : 0, 8, 17, 4.5, 0, 0, TAU);
    ctx.fill();
    ctx.restore();
  }

  function drawEar(ctx, ex, ey, rot, t, PAL, isFar = false) {
    const sway = Math.sin(t * 2.1 + ex * 0.1) * 0.035;
    ctx.save();
    ctx.translate(ex, ey);
    ctx.rotate(rot + sway);

    ctx.fillStyle = "rgba(130, 78, 5, 0.20)";
    ctx.beginPath();
    ctx.ellipse(0, 6, 12, 5.5, 0, 0, TAU);
    ctx.fill();

    ctx.fillStyle = makeClayGrad(
      ctx,
      0,
      -18,
      28,
      isFar ? PAL.bodyMid : PAL.bodyHi,
      isFar ? PAL.bodySh : PAL.bodyMid,
      PAL.bodySh
    );
    ctx.beginPath();
    ctx.moveTo(0, 6);
    ctx.bezierCurveTo(-17, -4, -21, -32, -2, -40);
    ctx.bezierCurveTo(15, -44, 20, -18, 8, 4);
    ctx.closePath();
    ctx.fill();

    ctx.strokeStyle = "rgba(160, 95, 6, 0.25)";
    ctx.lineWidth = 2;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.quadraticCurveTo(1, -14, 0, -24);
    ctx.stroke();
    ctx.restore();
  }

  function drawHankoBadge(ctx, x, y, PAL, sx = 1) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(sx, 1);
    ctx.rotate(-0.08);
    ctx.fillStyle = "rgba(200, 35, 51, 0.10)";
    ctx.strokeStyle = PAL.crimson;
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.roundRect(-12, -12, 24, 24, 5);
    ctx.fill();
    ctx.stroke();

    ctx.font = '700 14px "Shippori Mincho", "Noto Serif JP", serif';
    ctx.fillStyle = PAL.crimson;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("余", 0, 1);
    ctx.restore();
  }

  function drawAnalyticalGlasses(ctx, fx, fy, mood, t, opts, PAL, sideMode = false) {
    const lensR = 16.5;
    let gy = fy;
    let gTilt = 0;
    if (mood === "tired") {
      gy += 5;
      gTilt = -0.04;
    } else if (mood === "anxious") {
      gy += 2;
      gTilt = -0.05 + Math.sin(t * 10) * 0.012;
    }
    if (typeof opts.glassesSlip === "number") gy += opts.glassesSlip;

    ctx.save();
    ctx.translate(fx, gy);
    ctx.rotate(gTilt);
    ctx.translate(-fx, -gy);

    const hasGlint = mood === "determined" || mood === "deep_focus" || opts.glassesGlint;
    if (sideMode) {
      // Side profile: single visible round lens + side temple arm going back toward ear
      const cx = fx;
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(cx, gy, lensR * 0.72, lensR, 0, 0, TAU);
      ctx.fillStyle = "rgba(255, 253, 248, 0.18)";
      ctx.fill();
      ctx.clip();
      ctx.fillStyle = hasGlint ? "rgba(255,255,255,0.45)" : "rgba(255,255,255,0.22)";
      ctx.fillRect(cx - 8, gy - lensR, 6, lensR * 2);
      ctx.restore();

      ctx.strokeStyle = PAL.glasses;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.ellipse(cx, gy, lensR * 0.72, lensR, 0, 0, TAU);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(cx - lensR * 0.72, gy - 2);
      ctx.lineTo(cx - 46, gy - 4);
      ctx.stroke();
      ctx.restore();
      return;
    }

    const lx = fx - 27;
    const rx = fx + 27;
    [lx, rx].forEach((cx) => {
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, gy, lensR - 1, 0, TAU);
      ctx.fillStyle = "rgba(255, 253, 248, 0.16)";
      ctx.fill();
      ctx.clip();
      const shift = hasGlint ? Math.sin(t * 2.4) * 7 : -2;
      ctx.fillStyle = hasGlint ? "rgba(255,255,255,0.45)" : "rgba(255,255,255,0.2)";
      ctx.beginPath();
      ctx.moveTo(cx - 10 + shift, gy - lensR);
      ctx.lineTo(cx - 3 + shift, gy - lensR);
      ctx.lineTo(cx - 14 + shift, gy + lensR);
      ctx.lineTo(cx - 21 + shift, gy + lensR);
      ctx.closePath();
      ctx.fill();
      ctx.restore();

      ctx.strokeStyle = PAL.glasses;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(cx, gy, lensR, 0, TAU);
      ctx.stroke();
    });

    ctx.strokeStyle = PAL.glasses;
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.moveTo(lx + lensR - 0.5, gy - 1);
    ctx.quadraticCurveTo(fx, gy - 5, rx - lensR + 0.5, gy - 1);
    ctx.stroke();
    ctx.restore();
  }

  function drawFaceEye(ctx, cx, cy, erx, ery, mood, blink, lookX, lookY, idx, PAL) {
    ctx.fillStyle = "rgba(120, 70, 5, 0.16)";
    ctx.beginPath();
    ctx.ellipse(cx, cy + 1.5, erx + 2, ery + 2, 0, 0, TAU);
    ctx.fill();

    ctx.fillStyle = "#161412";
    ctx.beginPath();
    ctx.ellipse(cx, cy, erx, Math.max(1.8, ery * blink), 0, 0, TAU);
    ctx.fill();

    if (blink > 0.45 && mood !== "tired") {
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(cx - 2.3 + lookX * 1.4, cy - 3.0 + lookY * 1.4, 2.5, 0, TAU);
      ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,0.45)";
      ctx.beginPath();
      ctx.arc(cx + 2.0, cy + 2.4, 1.1, 0, TAU);
      ctx.fill();
    }

    if (mood === "tired") {
      ctx.fillStyle = PAL.bodyMid;
      ctx.beginPath();
      ctx.ellipse(cx, cy - 3.5, erx + 2, 5.5, 0, Math.PI, TAU);
      ctx.fill();
    }

    if (mood === "determined" || mood === "anxious" || mood === "deep_focus") {
      ctx.strokeStyle = PAL.inkSoft;
      ctx.lineWidth = 3.2;
      ctx.lineCap = "round";
      ctx.beginPath();
      if (mood === "determined") {
        const d = idx === 0 ? 1 : -1;
        ctx.moveTo(cx - 8, cy - 14 - d * 3);
        ctx.lineTo(cx + 8, cy - 14 + d * 3);
      } else if (mood === "anxious") {
        const d = idx === 0 ? -1 : 1;
        ctx.moveTo(cx - 8, cy - 15 - d * 3.5);
        ctx.lineTo(cx + 8, cy - 15 + d * 3.5);
      } else {
        ctx.moveTo(cx - 7.5, cy - 14);
        ctx.lineTo(cx + 7.5, cy - 14);
      }
      ctx.stroke();
    }
  }

  function drawBuddy(ctx, t, opts = {}) {
    const PAL = opts.palette ? { ...DEFAULT_PALETTE, ...opts.palette } : DEFAULT_PALETTE;
    const {
      x = 0,
      y = 0,
      scale = 1,
      view = "front", // "front" | "side" | "back"
      facing = 1, // 1 = facing right (in side view), -1 = facing left
      mood = "calm_happy",
      tilt = 0,
      squashX = 1,
      squashY = 1,
      lookX = 0,
      lookY = 0,
      runPhase = 0,
      leftArm = { cx: -92, cy: -54, ex: -102, ey: -26, rot: 0.35 },
      rightArm = { cx: 92, cy: -54, ex: 102, ey: -26, rot: -0.35 },
      armsInFront = false, // true when both arms hold a front prop (report, bills)
      showShadow = true,
      darkStage = false,
      boilAmp = 0.4,
      glasses = false,
      showHanko = true,
    } = opts;

    const blinkT = (t + 0.8) % 3.6;
    const blink = blinkT < 0.12 ? Math.abs(Math.cos((blinkT / 0.12) * Math.PI)) : 1;
    const breath = Math.sin(t * 2.3) * 2.2;

    ctx.save();
    ctx.translate(x, y + breath);
    ctx.scale(scale * facing, scale);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);

    // Soft studio ground contact shadow
    if (showShadow) {
      const shGrad = ctx.createRadialGradient(0, 32, 6, 0, 32, 82);
      shGrad.addColorStop(0, darkStage ? "rgba(0, 0, 0, 0.45)" : "rgba(20, 18, 16, 0.20)");
      shGrad.addColorStop(0.55, darkStage ? "rgba(0, 0, 0, 0.18)" : "rgba(20, 18, 16, 0.08)");
      shGrad.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = shGrad;
      ctx.beginPath();
      ctx.ellipse(0, 32, 82, 18, 0, 0, TAU);
      ctx.fill();
    }

    const b = (id) => boil(t, id, boilAmp);

    // =========================================================================
    // VIEW: SIDE PROFILE (Facing +X in local space; flipped by `facing = -1`)
    // =========================================================================
    if (view === "side") {
      // Far ear (slightly behind)
      drawEar(ctx, 8, -158, 0.16, t, PAL, true);

      // Far leg & arm (behind torso) — contra-phase stride:
      // Moving forward (+X) means d/dt(sin) = cos > 0 -> LIFT when cos > 0 for Near, when -cos > 0 for Far!
      const strideA = runPhase ? Math.sin(runPhase) : 0;
      const strideB = runPhase ? -Math.sin(runPhase) : 0;
      const liftNear = runPhase ? Math.max(0, Math.cos(runPhase)) : 0;
      const liftFar = runPhase ? Math.max(0, -Math.cos(runPhase)) : 0;
      const footXFar = -4 + strideB * 20;
      const footYFar = 16 - liftFar * 15;
      const footXNear = 4 + strideA * 20;
      const footYNear = 16 - liftNear * 15;
      const angFar = runPhase ? (-liftFar * 0.25 + Math.max(0, -strideB) * 0.18) : 0;
      const angNear = runPhase ? (-liftNear * 0.25 + Math.max(0, -strideA) * 0.18) : 0;

      drawClayFoot(ctx, footXFar, footYFar, 0, angFar, PAL, true, true);
      drawClayArm(ctx, 12, -66, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL, true);

      // Sculpted Side-Profile Pear Body (curved belly facing +X, rounded back -X)
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(-4 + b(1), -162 + b(2));
      ctx.bezierCurveTo(46, -162, 74, -110, 74, -52);
      ctx.bezierCurveTo(74, -4, 48, 16, 0, 16);
      ctx.bezierCurveTo(-56, 16, -70, -14, -68, -62);
      ctx.bezierCurveTo(-66, -118, -44, -162, -4 + b(1), -162 + b(2));
      ctx.closePath();
      ctx.fillStyle = makeClayGrad(ctx, 8, -76, 102, PAL.bodyHi, PAL.bodyMid, PAL.bodySh);
      ctx.fill();

      // Cream belly wrapping front side edge (+X)
      ctx.save();
      ctx.clip();
      ctx.fillStyle = makeClayGrad(ctx, 42, -30, 56, PAL.bellyHi, PAL.bellyMid, PAL.bellySh);
      ctx.beginPath();
      ctx.ellipse(54, -22, 34, 40, -0.06, 0, TAU);
      ctx.fill();
      if (showHanko) {
        drawHankoBadge(ctx, 44, -18, PAL, 0.78);
      }
      ctx.restore();
      ctx.restore();

      // Near ear
      drawEar(ctx, -10, -158, -0.08, t, PAL, false);

      // Side Face near leading +X edge
      const fx = 42;
      const fy = -98;
      ctx.fillStyle = PAL.cheek;
      ctx.beginPath();
      ctx.ellipse(fx - 10, fy + 16, 9, 6, 0, 0, TAU);
      ctx.fill();

      const erx = mood === "shocked" ? 8.5 : 7.0;
      const ery = mood === "shocked" ? 11.2 : mood === "tired" ? 4.8 : 9.6;
      drawFaceEye(ctx, fx + 4, fy, erx, ery, mood, blink, 0.4, 0, 0, PAL);

      if (glasses) {
        drawAnalyticalGlasses(ctx, fx + 4, fy, mood, t, opts, PAL, true);
      }

      // Side profile smile/mouth at edge
      ctx.strokeStyle = PAL.inkSoft;
      ctx.lineWidth = 3.0;
      ctx.lineCap = "round";
      ctx.beginPath();
      if (mood === "determined") {
        ctx.moveTo(fx + 14, fy + 14);
        ctx.lineTo(fx + 26, fy + 12);
      } else {
        ctx.moveTo(fx + 14, fy + 12);
        ctx.quadraticCurveTo(fx + 22, fy + 16, fx + 26, fy + 11);
      }
      ctx.stroke();

      // Near leg & near arm
      drawClayFoot(ctx, footXNear, footYNear, 0, angNear, PAL, true, false);
      drawClayArm(ctx, -4, -66, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL, false);

      ctx.restore();
      return;
    }

    // =========================================================================
    // VIEW: BACK VIEW
    // =========================================================================
    if (view === "back") {
      const legL = runPhase ? Math.sin(runPhase) * 0.28 : -0.05;
      const legR = runPhase ? -Math.sin(runPhase) * 0.28 : 0.05;
      drawClayFoot(ctx, -32, 16, 0, legL, PAL, false, true);
      drawClayFoot(ctx, 32, 16, 0, legR, PAL, false, true);

      drawClayArm(ctx, -70, -68, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL, false);
      drawClayArm(ctx, 70, -68, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL, false);

      drawEar(ctx, -24, -158, -0.42, t, PAL, false);
      drawEar(ctx, 24, -158, 0.42, t, PAL, false);

      ctx.save();
      ctx.beginPath();
      ctx.moveTo(0 + b(1), -164 + b(2));
      ctx.bezierCurveTo(64, -164, 86, -112, 84, -56);
      ctx.bezierCurveTo(84, -8, 66, 16, 0, 16);
      ctx.bezierCurveTo(-66, 16, -84, -8, -84, -56);
      ctx.bezierCurveTo(-86, -112, -64, -164, 0 + b(1), -164 + b(2));
      ctx.closePath();
      ctx.fillStyle = makeClayGrad(ctx, 0, -86, 112, PAL.bodyHi, PAL.bodyMid, PAL.bodySh);
      ctx.fill();

      // Cute back obifu strap (帯封) & tiny cream bookmark tail so back view has editorial personality
      ctx.save();
      ctx.clip();
      ctx.fillStyle = PAL.paper;
      ctx.fillRect(-86, -34, 172, 16);
      ctx.fillStyle = PAL.crimson;
      ctx.fillRect(-14, -34, 28, 16);
      ctx.restore();
      ctx.restore();

      ctx.restore();
      return;
    }

    // =========================================================================
    // VIEW: FRONT (Default 3/4 expressive view)
    // =========================================================================
    const legL = runPhase ? Math.sin(runPhase) * 0.32 : -0.06;
    const legR = runPhase ? -Math.sin(runPhase) * 0.32 : 0.06;
    const kickL = runPhase ? Math.max(0, -Math.cos(runPhase)) * -10 : 0;
    const kickR = runPhase ? Math.max(0, Math.cos(runPhase)) * -10 : 0;
    drawClayFoot(ctx, -32, 16, kickL, legL, PAL);
    drawClayFoot(ctx, 32, 16, kickR, legR, PAL);

    if (!armsInFront) {
      drawClayArm(ctx, -70, -68, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL);
    }

    drawEar(ctx, -22, -160, -0.44 + tilt * 0.5, t, PAL, false);
    drawEar(ctx, 22, -160, 0.44 + tilt * 0.5, t, PAL, false);

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(0 + b(1), -164 + b(2));
    ctx.bezierCurveTo(64, -164, 86, -112, 84, -56);
    ctx.bezierCurveTo(84, -8, 66, 16, 0, 16);
    ctx.bezierCurveTo(-66, 16, -84, -8, -84, -56);
    ctx.bezierCurveTo(-86, -112, -64, -164, 0 + b(1), -164 + b(2));
    ctx.closePath();

    ctx.fillStyle = makeClayGrad(ctx, 0, -76, 108, PAL.bodyHi, PAL.bodyMid, PAL.bodySh);
    ctx.fill();

    ctx.save();
    ctx.clip();
    ctx.strokeStyle = PAL.bodyRim;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(0, -76, 86, -0.3, Math.PI * 0.65);
    ctx.stroke();

    ctx.fillStyle = makeClayGrad(ctx, 0, -34, 60, PAL.bellyHi, PAL.bellyMid, PAL.bellySh);
    ctx.beginPath();
    ctx.ellipse(lookX * 6, -24, 54, 42, 0, 0, TAU);
    ctx.fill();

    if (showHanko) {
      drawHankoBadge(ctx, 28 + lookX * 5, -18, PAL);
    }
    ctx.restore();
    ctx.restore();

    const fx = lookX * 13;
    const fy = -98 + lookY * 8;

    if (mood === "calm_happy" || mood === "deep_focus") {
      ctx.fillStyle = PAL.cheek;
      ctx.beginPath();
      ctx.ellipse(fx - 40, fy + 16, 11, 6.5, 0, 0, TAU);
      ctx.ellipse(fx + 40, fy + 16, 11, 6.5, 0, 0, TAU);
      ctx.fill();
    }

    [-26, 26].forEach((ex, idx) => {
      const cx = fx + ex;
      const cy = fy;
      if (mood === "calm_happy" && opts.happyEyes) {
        ctx.strokeStyle = PAL.ink;
        ctx.lineWidth = 4.2;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(cx, cy + 3, 9, Math.PI * 1.15, Math.PI * 1.85);
        ctx.stroke();
        return;
      }
      const erx = mood === "shocked" ? 10.2 : mood === "anxious" ? 9.2 : 8.2;
      const ery = mood === "shocked" ? 11.8 : mood === "tired" ? 4.8 : 9.8;
      drawFaceEye(ctx, cx, cy, erx, ery, mood, blink, lookX, lookY, idx, PAL);
    });

    ctx.strokeStyle = PAL.inkSoft;
    ctx.lineWidth = 3.2;
    ctx.lineCap = "round";
    ctx.beginPath();
    if (mood === "calm_happy") {
      ctx.arc(fx, fy + 10, 7.5, 0.18 * Math.PI, 0.82 * Math.PI);
    } else if (mood === "shocked") {
      ctx.fillStyle = "#2A1F1B";
      ctx.ellipse(fx, fy + 15, 5.5, 7.2, 0, 0, TAU);
      ctx.fill();
    } else if (mood === "anxious") {
      ctx.moveTo(fx - 8, fy + 15);
      ctx.quadraticCurveTo(fx - 3, fy + 11, fx, fy + 15);
      ctx.quadraticCurveTo(fx + 3, fy + 19, fx + 8, fy + 15);
    } else if (mood === "determined") {
      ctx.moveTo(fx - 8, fy + 14);
      ctx.quadraticCurveTo(fx, fy + 11, fx + 8, fy + 14);
    } else if (mood === "tired") {
      ctx.moveTo(fx - 7, fy + 15);
      ctx.lineTo(fx + 7, fy + 15);
    } else {
      ctx.moveTo(fx - 6, fy + 13);
      ctx.quadraticCurveTo(fx, fy + 16, fx + 6, fy + 13);
    }
    ctx.stroke();

    if (glasses) {
      drawAnalyticalGlasses(ctx, fx, fy, mood, t, opts, PAL, false);
    }

    if (mood === "anxious" || mood === "shocked") {
      const dropGrad = ctx.createRadialGradient(-56, -124, 1, -54, -120, 12);
      dropGrad.addColorStop(0, "#E0F7FF");
      dropGrad.addColorStop(1, "#5FA8D3");
      ctx.fillStyle = dropGrad;
      ctx.beginPath();
      ctx.moveTo(-54, -132);
      ctx.quadraticCurveTo(-63, -116, -54, -112);
      ctx.quadraticCurveTo(-45, -116, -54, -132);
      ctx.fill();
    }

    if (!armsInFront) {
      drawClayArm(ctx, 70, -68, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL);
    }

    ctx.restore();
  }

  function drawFrontHoldingHands(ctx, t, opts = {}) {
    const PAL = opts.palette ? { ...DEFAULT_PALETTE, ...opts.palette } : DEFAULT_PALETTE;
    const {
      x = 0,
      y = 0,
      scale = 1,
      facing = 1,
      tilt = 0,
      squashX = 1,
      squashY = 1,
      leftArm,
      rightArm,
    } = opts;
    const breath = Math.sin(t * 2.3) * 2.2;
    ctx.save();
    ctx.translate(x, y + breath);
    ctx.scale(scale * facing, scale);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);
    if (leftArm) drawClayArm(ctx, -72, -62, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL);
    if (rightArm) drawClayArm(ctx, 72, -62, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL);
    ctx.restore();
  }

  global.YohakuRig = {
    PALETTE: DEFAULT_PALETTE,
    drawBuddy,
    drawFrontHoldingHands,
    makeClayGrad,
    boil,
    lerpArm,
    takeSquash,
  };
})(window);
