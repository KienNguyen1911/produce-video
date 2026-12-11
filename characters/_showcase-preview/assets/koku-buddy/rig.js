/**
 * Koku-san (刻さん) — CH03 Archival Documentary Matte Clay Mascot Rig (v2.0 · Distinctive Scholar-Kabuto Silhouette + 3-View Turnaround)
 * Features sculpted Indigo-Slate Scholar/Kabuto hood with Antique-Gold Crescent Crest (三日月),
 * Haori robe collar, Vermilion 刻 Kamon Seal, and full Front / Side / Back views.
 */
(function (global) {
  const TAU = Math.PI * 2;

  const DEFAULT_PALETTE = {
    headHi: "#FBF5E8",
    headMid: "#EAE0CA",
    headSh: "#BDB094",
    hoodHi: "#3E4F61",
    hoodMid: "#24313E",
    hoodSh: "#121922",
    hoodRim: "rgba(212, 175, 106, 0.55)",
    torsoHi: "#344454",
    torsoMid: "#1F2B36",
    torsoSh: "#10161D",
    goldHi: "#F5DC9E",
    goldMid: "#D4AF6A",
    goldSh: "#947236",
    crimson: "#D13B2E",
    crimsonDark: "#8F2018",
    ink: "#141210",
    inkSoft: "#2A2622",
    cheek: "rgba(209, 98, 82, 0.28)",
    paper: "#F4EFE4",
    paperShade: "#DDD3BE",
  };

  function hash(n) {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return s - Math.floor(s);
  }

  function boil(t, id, amp = 0.35) {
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
    if (isFar) ctx.globalAlpha = 0.92;
    const ao = ctx.createRadialGradient(sx, sy, 2, sx, sy, 20);
    ao.addColorStop(0, "rgba(10, 14, 20, 0.35)");
    ao.addColorStop(1, "rgba(10, 14, 20, 0)");
    ctx.fillStyle = ao;
    ctx.beginPath();
    ctx.arc(sx, sy, 20, 0, TAU);
    ctx.fill();

    const bx = boil(t, seedId, 0.35);
    const by = boil(t, seedId + 1, 0.35);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    ctx.strokeStyle = PAL.headSh;
    ctx.lineWidth = 19;
    ctx.beginPath();
    ctx.moveTo(sx + 1.5, sy + 2.5);
    ctx.quadraticCurveTo(cx + bx + 1.5, cy + by + 2.5, ex + 1, ey + 2);
    ctx.stroke();

    ctx.strokeStyle = isFar ? PAL.headSh : PAL.headMid;
    ctx.lineWidth = 17.5;
    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.quadraticCurveTo(cx + bx, cy + by, ex, ey);
    ctx.stroke();

    if (!isFar) {
      ctx.save();
      ctx.globalAlpha = 0.7;
      ctx.strokeStyle = PAL.headHi;
      ctx.lineWidth = 7.5;
      ctx.beginPath();
      ctx.moveTo(sx - 2, sy - 2.5);
      ctx.quadraticCurveTo(cx + bx - 2, cy + by - 2.5, ex - 1.5, ey - 2);
      ctx.stroke();
      ctx.restore();
    }

    ctx.translate(ex, ey);
    ctx.rotate(handAngle);
    ctx.fillStyle = makeClayGrad(
      ctx,
      0,
      0,
      14,
      isFar ? PAL.headMid : PAL.headHi,
      isFar ? PAL.headSh : PAL.headMid,
      PAL.headSh
    );
    ctx.beginPath();
    ctx.ellipse(0, 0, 13, 11, 0, 0, TAU);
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
      24,
      isFar ? PAL.headMid : PAL.headHi,
      isFar ? PAL.headSh : PAL.headMid,
      PAL.headSh
    );
    ctx.beginPath();
    if (sideMode) {
      ctx.ellipse(6, 0, 23, 12.5, 0, 0, TAU);
    } else {
      ctx.ellipse(0, 0, 20, 12.5, 0, 0, TAU);
    }
    ctx.fill();
    ctx.fillStyle = "rgba(18, 20, 24, 0.2)";
    ctx.beginPath();
    ctx.ellipse(sideMode ? 5 : 0, 7.5, 16, 4.2, 0, 0, TAU);
    ctx.fill();
    ctx.restore();
  }

  function drawWaxSealMedallion(ctx, x, y, PAL, sx = 1) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(sx, 1);
    ctx.rotate(-0.07);
    ctx.fillStyle = makeClayGrad(ctx, 0, 0, 14, PAL.goldHi, PAL.goldMid, PAL.goldSh);
    ctx.beginPath();
    ctx.arc(0, 0, 12.5, 0, TAU);
    ctx.fill();

    ctx.fillStyle = makeClayGrad(ctx, 0, 0, 10, "#EE5345", PAL.crimson, PAL.crimsonDark);
    ctx.beginPath();
    ctx.arc(0, 0, 9.5, 0, TAU);
    ctx.fill();

    ctx.font = '700 11px "Shippori Mincho", "Noto Serif JP", serif';
    ctx.fillStyle = "#FAF6EC";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("刻", 0, 0.5);
    ctx.restore();
  }

  function drawGoldCrescentCrest(ctx, x, y, scaleX, PAL) {
    // Iconic sculpted matte-gold crescent crest (三日月 — Date Masamune / Japanese Archivist motif)
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scaleX, 1);
    ctx.fillStyle = makeClayGrad(ctx, 0, -10, 28, PAL.goldHi, PAL.goldMid, PAL.goldSh);
    ctx.beginPath();
    ctx.moveTo(-24, -22);
    ctx.quadraticCurveTo(-8, 4, 0, 4);
    ctx.quadraticCurveTo(8, 4, 24, -22);
    ctx.quadraticCurveTo(10, -4, 0, -4);
    ctx.quadraticCurveTo(-10, -4, -24, -22);
    ctx.closePath();
    ctx.fill();

    // Tiny crimson dot jewel at crescent base
    ctx.fillStyle = makeClayGrad(ctx, 0, -1, 5, "#F26457", PAL.crimson, PAL.crimsonDark);
    ctx.beginPath();
    ctx.arc(0, -1, 4.2, 0, TAU);
    ctx.fill();
    ctx.restore();
  }

  function drawBrassMonocle(ctx, rx, ry, t, PAL, sideMode = false) {
    ctx.save();
    const r = 15.5;
    ctx.strokeStyle = PAL.goldMid;
    ctx.lineWidth = 2.8;
    ctx.beginPath();
    ctx.ellipse(rx, ry, sideMode ? r * 0.72 : r, r, 0, 0, TAU);
    ctx.stroke();

    ctx.save();
    ctx.beginPath();
    ctx.ellipse(rx, ry, (sideMode ? r * 0.72 : r) - 1.5, r - 1.5, 0, 0, TAU);
    ctx.clip();
    const shift = Math.sin(t * 2.1) * 5;
    ctx.fillStyle = "rgba(255, 250, 232, 0.34)";
    ctx.beginPath();
    ctx.moveTo(rx - 9 + shift, ry - r);
    ctx.lineTo(rx - 3 + shift, ry - r);
    ctx.lineTo(rx - 13 + shift, ry + r);
    ctx.lineTo(rx - 19 + shift, ry + r);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    ctx.strokeStyle = "rgba(212, 175, 106, 0.72)";
    ctx.lineWidth = 1.6;
    ctx.setLineDash([2, 2.5]);
    ctx.beginPath();
    ctx.moveTo(rx + (sideMode ? r * 0.65 : r) - 1, ry + 2);
    ctx.quadraticCurveTo(rx + 18, ry + 26, rx + 8, ry + 48);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
  }

  function drawFaceEye(ctx, cx, cy, erx, ery, mood, blink, lookX, lookY, idx, PAL) {
    ctx.fillStyle = "rgba(120, 105, 82, 0.20)";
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
      ctx.arc(cx - 2.3 + lookX * 1.4, cy - 2.8 + lookY * 1.4, 2.4, 0, TAU);
      ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,0.45)";
      ctx.beginPath();
      ctx.arc(cx + 2, cy + 2.4, 1.1, 0, TAU);
      ctx.fill();
    }

    if (mood === "tired") {
      ctx.fillStyle = PAL.headMid;
      ctx.beginPath();
      ctx.ellipse(cx, cy - 3.2, erx + 2, 5, 0, Math.PI, TAU);
      ctx.fill();
    }

    if (mood === "determined" || mood === "anxious" || mood === "deep_focus") {
      ctx.strokeStyle = PAL.inkSoft;
      ctx.lineWidth = 3.0;
      ctx.lineCap = "round";
      ctx.beginPath();
      if (mood === "determined") {
        const d = idx === 0 ? 1 : -1;
        ctx.moveTo(cx - 8, cy - 13 - d * 2.8);
        ctx.lineTo(cx + 8, cy - 13 + d * 2.8);
      } else if (mood === "anxious") {
        const d = idx === 0 ? -1 : 1;
        ctx.moveTo(cx - 8, cy - 14 - d * 3);
        ctx.lineTo(cx + 8, cy - 14 + d * 3);
      } else {
        ctx.moveTo(cx - 7.5, cy - 13);
        ctx.lineTo(cx + 7.5, cy - 13);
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
      facing = 1, // 1 = facing right in side view
      mood = "calm_happy",
      tilt = 0,
      headTilt = -0.05,
      squashX = 1,
      squashY = 1,
      lookX = 0,
      lookY = 0,
      runPhase = 0,
      leftArm = { cx: -86, cy: -38, ex: -96, ey: -10, rot: 0.35 },
      rightArm = { cx: 86, cy: -38, ex: 96, ey: -10, rot: -0.35 },
      armsInFront = false,
      showShadow = true,
      darkStage = true,
      boilAmp = 0.35,
      monocle = false,
      lanternGlow = 0,
    } = opts;

    const blinkT = (t + 1.1) % 3.8;
    const blink = blinkT < 0.12 ? Math.abs(Math.cos((blinkT / 0.12) * Math.PI)) : 1;
    const breath = Math.sin(t * 2.1) * 2.0;

    ctx.save();
    ctx.translate(x, y + breath);
    ctx.scale(scale * facing, scale);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);

    if (lanternGlow > 0.01) {
      const aura = ctx.createRadialGradient(55, -75, 10, 45, -75, 195);
      aura.addColorStop(0, `rgba(245, 196, 105, ${0.32 * lanternGlow})`);
      aura.addColorStop(0.5, `rgba(212, 145, 65, ${0.12 * lanternGlow})`);
      aura.addColorStop(1, "rgba(212, 145, 65, 0)");
      ctx.fillStyle = aura;
      ctx.beginPath();
      ctx.arc(45, -75, 195, 0, TAU);
      ctx.fill();
    }

    if (showShadow) {
      const shGrad = ctx.createRadialGradient(0, 32, 6, 0, 32, 82);
      shGrad.addColorStop(0, darkStage ? "rgba(0, 0, 0, 0.58)" : "rgba(20, 18, 16, 0.22)");
      shGrad.addColorStop(0.58, darkStage ? "rgba(0, 0, 0, 0.24)" : "rgba(20, 18, 16, 0.08)");
      shGrad.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = shGrad;
      ctx.beginPath();
      ctx.ellipse(0, 32, 82, 18, 0, 0, TAU);
      ctx.fill();
    }

    const b = (id) => boil(t, id, boilAmp);

    // =========================================================================
    // VIEW: SIDE PROFILE (Facing +X)
    // =========================================================================
    if (view === "side") {
      const strideA = runPhase ? Math.sin(runPhase) : 0;
      const strideB = runPhase ? -Math.sin(runPhase) : 0;
      const liftNear = runPhase ? Math.max(0, Math.cos(runPhase)) : 0;
      const liftFar = runPhase ? Math.max(0, -Math.cos(runPhase)) : 0;
      const footXFar = -4 + strideB * 18;
      const footYFar = 17 - liftFar * 13;
      const footXNear = 4 + strideA * 18;
      const footYNear = 17 - liftNear * 13;
      const angFar = runPhase ? (-liftFar * 0.22 + Math.max(0, -strideB) * 0.16) : 0;
      const angNear = runPhase ? (-liftNear * 0.22 + Math.max(0, -strideA) * 0.16) : 0;

      drawClayFoot(ctx, footXFar, footYFar, 0, angFar, PAL, true, true);
      drawClayArm(ctx, 10, -48, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL, true);

      // Haori Torso (Side profile with curved back-cape & cream collar strip in front)
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(-4 + b(1), -82 + b(2));
      ctx.bezierCurveTo(44, -82, 56, -42, 52, -8);
      ctx.bezierCurveTo(50, 14, 34, 18, 0, 18);
      ctx.bezierCurveTo(-48, 18, -62, 10, -64, -18);
      ctx.bezierCurveTo(-66, -54, -48, -82, -4 + b(1), -82 + b(2));
      ctx.closePath();
      ctx.fillStyle = makeClayGrad(ctx, 6, -34, 78, PAL.torsoHi, PAL.torsoMid, PAL.torsoSh);
      ctx.fill();

      ctx.save();
      ctx.clip();
      ctx.strokeStyle = PAL.hoodRim;
      ctx.lineWidth = 3.2;
      ctx.stroke();

      // Cream/Gold Haori Front Lapel strip
      ctx.fillStyle = makeClayGrad(ctx, 44, -38, 36, PAL.goldHi, PAL.goldMid, PAL.goldSh);
      ctx.beginPath();
      ctx.ellipse(48, -38, 14, 42, -0.08, 0, TAU);
      ctx.fill();
      ctx.restore();

      drawWaxSealMedallion(ctx, 22, -34, PAL, 0.85);
      ctx.restore();

      // Side Head + Sculpted Scholar-Kabuto Hood & Gold Crescent Crest
      ctx.save();
      ctx.translate(4, -118);
      ctx.rotate(headTilt * 0.5);

      // Inner Parchment Face
      ctx.beginPath();
      ctx.ellipse(4, 2, 56, 47, 0, 0, TAU);
      ctx.fillStyle = makeClayGrad(ctx, 12, -4, 64, PAL.headHi, PAL.headMid, PAL.headSh);
      ctx.fill();

      // Sculpted Indigo Scholar/Kabuto Hood covering crown & back of head + sweeping neck-guard flap
      ctx.beginPath();
      ctx.moveTo(48, -14);
      ctx.bezierCurveTo(36, -50, -24, -56, -56, -24);
      ctx.bezierCurveTo(-74, 0, -70, 32, -48, 44);
      ctx.bezierCurveTo(-24, 48, -12, 34, -14, 12);
      ctx.bezierCurveTo(-16, -6, 16, -18, 48, -14);
      ctx.closePath();
      ctx.fillStyle = makeClayGrad(ctx, -12, -16, 76, PAL.hoodHi, PAL.hoodMid, PAL.hoodSh);
      ctx.fill();
      ctx.strokeStyle = PAL.hoodRim;
      ctx.lineWidth = 2.4;
      ctx.stroke();

      // Gold crescent crest facing forward
      drawGoldCrescentCrest(ctx, 42, -30, 0.55, PAL);

      // Side eye + mouth on leading +X face
      const fx = 32;
      const fy = 6;
      const erx = mood === "shocked" ? 8.2 : 6.8;
      const ery = mood === "shocked" ? 10.6 : mood === "tired" ? 4.4 : 9.0;
      drawFaceEye(ctx, fx, fy, erx, ery, mood, blink, 0.4, 0, 0, PAL);
      if (monocle) drawBrassMonocle(ctx, fx, fy, t, PAL, true);

      ctx.strokeStyle = PAL.inkSoft;
      ctx.lineWidth = 2.8;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(fx + 14, fy + 11);
      ctx.quadraticCurveTo(fx + 20, fy + 14, fx + 24, fy + 10);
      ctx.stroke();
      ctx.restore();

      drawClayFoot(ctx, footXNear, footYNear, 0, angNear, PAL, true, false);
      drawClayArm(ctx, -2, -48, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL, false);
      ctx.restore();
      return;
    }

    // =========================================================================
    // VIEW: BACK VIEW
    // =========================================================================
    if (view === "back") {
      drawClayFoot(ctx, -28, 17, 0, -0.05, PAL, false, true);
      drawClayFoot(ctx, 28, 17, 0, 0.05, PAL, false, true);

      drawClayArm(ctx, -58, -50, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL, false);
      drawClayArm(ctx, 58, -50, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL, false);

      // Back Torso with diagonal strapped historical scroll
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(0 + b(1), -82 + b(2));
      ctx.bezierCurveTo(56, -82, 68, -42, 65, -8);
      ctx.bezierCurveTo(63, 14, 48, 18, 0, 18);
      ctx.bezierCurveTo(-48, 18, -63, 14, -65, -8);
      ctx.bezierCurveTo(-68, -42, -56, -82, 0 + b(1), -82 + b(2));
      ctx.closePath();
      ctx.fillStyle = makeClayGrad(ctx, 0, -40, 82, PAL.torsoHi, PAL.torsoMid, PAL.torsoSh);
      ctx.fill();
      ctx.strokeStyle = PAL.hoodRim;
      ctx.lineWidth = 3;
      ctx.stroke();

      // Diagonal strapped historical scroll pack across back
      ctx.save();
      ctx.translate(0, -34);
      ctx.rotate(-0.6);
      ctx.fillStyle = PAL.paper;
      ctx.strokeStyle = PAL.goldMid;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.roundRect(-42, -9, 84, 18, 6);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = PAL.crimson;
      ctx.fillRect(-6, -9, 12, 18);
      ctx.restore();
      ctx.restore();

      // Back of Indigo Scholar/Kabuto Hood covering whole back of head
      ctx.save();
      ctx.translate(0, -118);
      ctx.beginPath();
      ctx.ellipse(0, -4, 68, 50, 0, 0, TAU);
      ctx.fillStyle = makeClayGrad(ctx, 0, -14, 78, PAL.hoodHi, PAL.hoodMid, PAL.hoodSh);
      ctx.fill();
      ctx.strokeStyle = PAL.hoodRim;
      ctx.lineWidth = 2.8;
      ctx.stroke();
      // Gold crescent horns peeking over crown
      drawGoldCrescentCrest(ctx, 0, -42, 1.0, PAL);
      ctx.restore();

      ctx.restore();
      return;
    }

    // =========================================================================
    // VIEW: FRONT (Distinctive Scholar-Kabuto Hood + Haori Lapel + Crescent Crest)
    // =========================================================================
    const legL = runPhase ? Math.sin(runPhase) * 0.3 : -0.05;
    const legR = runPhase ? -Math.sin(runPhase) * 0.3 : 0.05;
    drawClayFoot(ctx, -28, 17, 0, legL, PAL);
    drawClayFoot(ctx, 28, 17, 0, legR, PAL);

    if (!armsInFront) {
      drawClayArm(ctx, -58, -50, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL);
    }

    // LOWER TIER: Deep Indigo-Slate Haori Robe Torso with V-Collar & Vermilion Kamon
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(0 + b(1), -82 + b(2));
    ctx.bezierCurveTo(56, -82, 68, -42, 65, -8);
    ctx.bezierCurveTo(63, 14, 48, 18, 0, 18);
    ctx.bezierCurveTo(-48, 18, -63, 14, -65, -8);
    ctx.bezierCurveTo(-68, -42, -56, -82, 0 + b(1), -82 + b(2));
    ctx.closePath();

    ctx.fillStyle = makeClayGrad(ctx, 0, -34, 82, PAL.torsoHi, PAL.torsoMid, PAL.torsoSh);
    ctx.fill();

    ctx.save();
    ctx.clip();
    ctx.strokeStyle = PAL.hoodRim;
    ctx.lineWidth = 3.4;
    ctx.beginPath();
    ctx.arc(0, -34, 65, -Math.PI * 0.85, Math.PI * 0.72);
    ctx.stroke();

    // Sculpted Haori Kimono V-Collar (襟)
    ctx.strokeStyle = PAL.goldMid;
    ctx.lineWidth = 7;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(-26, -82);
    ctx.lineTo(0, -40);
    ctx.lineTo(26, -82);
    ctx.stroke();

    ctx.fillStyle = PAL.paper;
    ctx.beginPath();
    ctx.moveTo(-16, -82);
    ctx.lineTo(0, -48);
    ctx.lineTo(16, -82);
    ctx.closePath();
    ctx.fill();

    // Soft neck AO
    const neckAO = ctx.createRadialGradient(0, -76, 6, 0, -76, 52);
    neckAO.addColorStop(0, "rgba(8, 12, 16, 0.5)");
    neckAO.addColorStop(1, "rgba(8, 12, 16, 0)");
    ctx.fillStyle = neckAO;
    ctx.beginPath();
    ctx.ellipse(0, -74, 52, 18, 0, 0, TAU);
    ctx.fill();
    ctx.restore();

    drawWaxSealMedallion(ctx, -28 + lookX * 4, -32, PAL);
    ctx.restore();

    // UPPER TIER: Sculpted Indigo Scholar-Kabuto Hood + Warm Parchment Face + Gold Crescent
    ctx.save();
    ctx.translate(0, -118);
    ctx.rotate(headTilt + Math.sin(t * 1.6) * 0.015);

    // Outer Indigo Matte-Clay Hood / Helmet Silhouette (gives distinct Japanese archivist outline!)
    ctx.beginPath();
    ctx.moveTo(0, -56);
    ctx.bezierCurveTo(54, -56, 76, -24, 74, 14);
    ctx.bezierCurveTo(72, 34, 62, 46, 46, 48);
    ctx.bezierCurveTo(22, 50, -22, 50, -46, 48);
    ctx.bezierCurveTo(-62, 46, -72, 34, -74, 14);
    ctx.bezierCurveTo(-76, -24, -54, -56, 0, -56);
    ctx.closePath();
    ctx.fillStyle = makeClayGrad(ctx, -8, -14, 84, PAL.hoodHi, PAL.hoodMid, PAL.hoodSh);
    ctx.fill();
    ctx.strokeStyle = PAL.hoodRim;
    ctx.lineWidth = 2.4;
    ctx.stroke();

    // Sculpted Gold Crescent Crest (三日月) at top front of hood
    drawGoldCrescentCrest(ctx, 0, -46, 1.0, PAL);

    // Warm Aged-Parchment Clay Face nestled inside the hood
    ctx.beginPath();
    ctx.ellipse(b(3) + lookX * 3, 6 + b(4), 56, 40, 0, 0, TAU);
    ctx.fillStyle = makeClayGrad(ctx, -4, 0, 62, PAL.headHi, PAL.headMid, PAL.headSh);
    ctx.fill();

    // Hood cheek-guard overlaps slightly at upper brow for 3D depth
    ctx.fillStyle = makeClayGrad(ctx, 0, -28, 48, PAL.hoodHi, PAL.hoodMid, PAL.hoodSh);
    ctx.beginPath();
    ctx.moveTo(-54, -8);
    ctx.quadraticCurveTo(0, -34, 54, -8);
    ctx.quadraticCurveTo(38, -42, 0, -42);
    ctx.quadraticCurveTo(-38, -42, -54, -8);
    ctx.closePath();
    ctx.fill();

    const fx = lookX * 11;
    const fy = 8 + lookY * 6;

    if (mood === "calm_happy" || mood === "deep_focus") {
      ctx.fillStyle = PAL.cheek;
      ctx.beginPath();
      ctx.ellipse(fx - 34, fy + 12, 9, 5, 0, 0, TAU);
      ctx.ellipse(fx + 34, fy + 12, 9, 5, 0, 0, TAU);
      ctx.fill();
    }

    [-22, 22].forEach((ex, idx) => {
      const cx = fx + ex;
      const cy = fy;
      if (mood === "calm_happy" && opts.happyEyes) {
        ctx.strokeStyle = PAL.inkSoft;
        ctx.lineWidth = 3.8;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(cx, cy + 2, 8.2, Math.PI * 1.15, Math.PI * 1.85);
        ctx.stroke();
        return;
      }
      const erx = mood === "shocked" ? 9.2 : mood === "anxious" ? 8.2 : 7.4;
      const ery = mood === "shocked" ? 10.8 : mood === "tired" ? 4.4 : 9.0;
      drawFaceEye(ctx, cx, cy, erx, ery, mood, blink, lookX, lookY, idx, PAL);
    });

    if (monocle) {
      drawBrassMonocle(ctx, fx + 22, fy, t, PAL, false);
    }

    ctx.strokeStyle = PAL.inkSoft;
    ctx.lineWidth = 3.0;
    ctx.lineCap = "round";
    ctx.beginPath();
    if (mood === "calm_happy") {
      ctx.arc(fx, fy + 9, 6.2, 0.18 * Math.PI, 0.82 * Math.PI);
    } else if (mood === "shocked") {
      ctx.fillStyle = "#2A1F1B";
      ctx.ellipse(fx, fy + 13.5, 5.0, 6.4, 0, 0, TAU);
      ctx.fill();
    } else if (mood === "anxious") {
      ctx.moveTo(fx - 7, fy + 12.5);
      ctx.quadraticCurveTo(fx - 2.5, fy + 9.5, fx, fy + 12.5);
      ctx.quadraticCurveTo(fx + 2.5, fy + 15.5, fx + 7, fy + 12.5);
    } else if (mood === "determined") {
      ctx.moveTo(fx - 7, fy + 12);
      ctx.quadraticCurveTo(fx, fy + 10, fx + 7, fy + 12);
    } else if (mood === "tired") {
      ctx.moveTo(fx - 6, fy + 12.5);
      ctx.lineTo(fx + 6, fy + 12.5);
    } else {
      ctx.moveTo(fx - 5.5, fy + 11.5);
      ctx.quadraticCurveTo(fx, fy + 14, fx + 5.5, fy + 11.5);
    }
    ctx.stroke();

    if (mood === "anxious" || mood === "shocked") {
      const dropGrad = ctx.createRadialGradient(-44, -12, 1, -42, -8, 10);
      dropGrad.addColorStop(0, "#E0F7FF");
      dropGrad.addColorStop(1, "#5FA8D3");
      ctx.fillStyle = dropGrad;
      ctx.beginPath();
      ctx.moveTo(-42, -18);
      ctx.quadraticCurveTo(-50, -6, -42, -2);
      ctx.quadraticCurveTo(-34, -6, -42, -18);
      ctx.fill();
    }

    ctx.restore(); // end head

    if (!armsInFront) {
      drawClayArm(ctx, 58, -50, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL);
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
    const breath = Math.sin(t * 2.1) * 2.0;
    ctx.save();
    ctx.translate(x, y + breath);
    ctx.scale(scale * facing, scale);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);
    if (leftArm) drawClayArm(ctx, -58, -46, leftArm.cx, leftArm.cy, leftArm.ex, leftArm.ey, leftArm.rot, t, 20, PAL);
    if (rightArm) drawClayArm(ctx, 58, -46, rightArm.cx, rightArm.cy, rightArm.ex, rightArm.ey, rightArm.rot, t, 30, PAL);
    ctx.restore();
  }

  global.KokuRig = {
    PALETTE: DEFAULT_PALETTE,
    drawBuddy,
    drawFrontHoldingHands,
    makeClayGrad,
    boil,
    lerpArm,
    takeSquash,
  };
})(window);
