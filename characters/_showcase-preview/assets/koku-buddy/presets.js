/**
 * Koku-san (刻さん) — CH03 Archival Documentary Action & Prop Presets (v2.0 · 3-View & Hand-Locked Props)
 */
(function (global) {
  const TAU = Math.PI * 2;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const o3 = (p) => 1 - (1 - p) ** 3;
  const io2 = (p) => (p < 0.5 ? 2 * p * p : 1 - (-2 * p + 2) ** 2 / 2);

  const ARM_REST_L = { cx: -86, cy: -38, ex: -96, ey: -10, rot: 0.35 };
  const ARM_REST_R = { cx: 86, cy: -38, ex: 96, ey: -10, rot: -0.35 };

  const ACTIONS = {
    idle(t, opts = {}) {
      return {
        view: opts.view || "front",
        mood: opts.mood || "calm_happy",
        tilt: Math.sin(t * 1.5) * 0.02,
        headTilt: opts.headTilt ?? -0.04,
        lookX: opts.lookX ?? 0,
        lookY: opts.lookY ?? 0,
        leftArm: ARM_REST_L,
        rightArm: ARM_REST_R,
      };
    },

    narrate_calm(t, opts = {}) {
      const gesture = Math.sin(t * 2.8) * 10;
      return {
        view: "front",
        mood: opts.mood || "deep_focus",
        tilt: -0.02,
        headTilt: -0.04,
        lookX: opts.lookX ?? 0.2,
        lookY: 0,
        leftArm: ARM_REST_L,
        rightArm: { cx: 94, cy: -62, ex: 108, ey: -54 + gesture, rot: -0.45 },
      };
    },

    lantern_inspect(t, opts = {}) {
      const swing = Math.sin(t * 2.2) * 5;
      return {
        view: "front",
        mood: opts.mood || "deep_focus",
        lanternGlow: 1.0,
        tilt: 0.03,
        headTilt: -0.03,
        lookX: 0.35,
        lookY: -0.05,
        leftArm: ARM_REST_L,
        rightArm: { cx: 102, cy: -74, ex: 112, ey: -88 + swing, rot: -0.3 },
      };
    },

    magnify_evidence(t, opts = {}) {
      // Hand grips the wooden/brass handle cleanly; glass lens extends upward & left!
      const scan = Math.sin(t * 2.0) * 6;
      return {
        view: "front",
        mood: "deep_focus",
        monocle: true,
        tilt: 0.04,
        headTilt: 0.04,
        lookX: 0.3,
        lookY: 0.16,
        leftArm: ARM_REST_L,
        rightArm: { cx: 98, cy: -56, ex: 104 + scan, ey: -46, rot: -0.42 },
      };
    },

    unroll_scroll(t, opts = {}) {
      const scan = Math.sin(t * 2.1) * 0.25;
      return {
        view: "front",
        armsInFront: true,
        mood: opts.mood || "deep_focus",
        tilt: 0.02,
        headTilt: -0.02,
        lookX: scan,
        lookY: 0.22,
        // Both arms visibly hold the left & right wooden rollers in front!
        leftArm: { cx: -80, cy: -40, ex: -48, ey: -34, rot: 0.2 },
        rightArm: { cx: 80, cy: -40, ex: 48, ey: -34, rot: -0.2 },
      };
    },

    point_warroom(t, opts = {}) {
      return {
        view: "front",
        mood: "determined",
        monocle: opts.monocle ?? false,
        tilt: 0.05,
        headTilt: -0.03,
        lookX: 0.45,
        lookY: -0.1,
        leftArm: ARM_REST_L,
        rightArm: { cx: 106, cy: -78, ex: 120, ey: -94, rot: -0.6 },
      };
    },

    turning_point_shock(t, opts = {}) {
      const tremor = Math.sin(t * 14) * 0.025;
      return {
        view: "front",
        mood: "shocked",
        tilt: -0.08 + tremor,
        headTilt: 0.08,
        squashX: 0.94,
        squashY: 1.07,
        lookX: opts.lookX ?? -0.2,
        lookY: -0.2,
        leftArm: { cx: -96, cy: -86, ex: -108, ey: -116, rot: 0.6 },
        rightArm: { cx: 96, cy: -86, ex: 108, ey: -116, rot: -0.6 },
      };
    },

    seal_verdict(t, opts = {}) {
      const { lerpArm } = global.KokuRig;
      const startAt = opts.startAt || 0;
      const lift = io2(seg(t, startAt, startAt + 0.35));
      const slam = o3(seg(t, startAt + 0.35, startAt + 0.62));
      const settle = o3(seg(t, startAt + 0.62, startAt + 1.15));

      const upArm = { cx: 102, cy: -102, ex: 112, ey: -136, rot: -0.45 };
      const downArm = { cx: 98, cy: -40, ex: 110, ey: -4, rot: 0.08 };
      let rightArm = downArm;
      if (lift > 0 && slam === 0) rightArm = lerpArm(ARM_REST_R, upArm, lift);
      else if (slam > 0 && settle === 0) rightArm = lerpArm(upArm, downArm, slam);
      else if (settle > 0) rightArm = lerpArm(downArm, { cx: 96, cy: -46, ex: 108, ey: -10, rot: 0.02 }, settle);

      return {
        view: "front",
        mood: "determined",
        tilt: -lift * 0.06 + slam * 0.12 - settle * 0.05,
        headTilt: -0.03,
        squashX: 1 - lift * 0.05 + slam * 0.1 - settle * 0.05,
        squashY: 1 + lift * 0.05 - slam * 0.1 + settle * 0.05,
        lookX: 0.35,
        lookY: 0.15,
        leftArm: ARM_REST_L,
        rightArm,
        sealProgress: slam,
      };
    },

    contemplate_history(t, opts = {}) {
      return {
        view: "front",
        mood: opts.mood || "deep_focus",
        tilt: 0.03,
        headTilt: -0.09,
        lookX: -0.25,
        lookY: -0.15,
        leftArm: ARM_REST_L,
        rightArm: { cx: 88, cy: -54, ex: 34, ey: -64, rot: -0.45 },
      };
    },

    adjust_monocle(t, opts = {}) {
      const nudge = Math.sin(t * 3.0) * 2.5;
      return {
        view: "front",
        mood: "deep_focus",
        monocle: true,
        tilt: -0.02,
        headTilt: -0.04,
        lookX: 0.25,
        leftArm: ARM_REST_L,
        rightArm: { cx: 98, cy: -84, ex: 54, ey: -110 + nudge, rot: -0.55 },
      };
    },

    march_walk(t, opts = {}) {
      // True Side Profile facing direction of travel!
      const speed = opts.speed || 6.2;
      const runPhase = t * speed;
      const swing = Math.sin(runPhase);
      return {
        view: "side",
        facing: opts.facing ?? 1,
        mood: opts.mood || "determined",
        tilt: 0.12,
        headTilt: -0.02,
        runPhase,
        leftArm: { cx: 8 + swing * 22, cy: -34, ex: 6 + swing * 32, ey: -18 - Math.max(0, swing) * 5, rot: -0.2 },
        rightArm: { cx: 8 - swing * 22, cy: -34, ex: 6 - swing * 32, ey: -18 - Math.max(0, -swing) * 5, rot: 0.2 },
      };
    },

    watch_warroom_back(t, opts = {}) {
      // True Back View looking into war-room map / archival screen
      return {
        view: "back",
        tilt: Math.sin(t * 1.4) * 0.015,
        leftArm: ARM_REST_L,
        rightArm: ARM_REST_R,
      };
    },

    salute_finale(t, opts = {}) {
      const w = Math.sin(t * 5.8) * 0.18;
      return {
        view: "front",
        mood: "calm_happy",
        happyEyes: true,
        tilt: -0.02,
        headTilt: -0.04,
        lookX: 0,
        leftArm: ARM_REST_L,
        rightArm: { cx: 96, cy: -82, ex: 112, ey: -118 + w * 18, rot: -0.6 + w },
      };
    },
  };

  function drawActionProp(ctx, t, actionName, opts = {}) {
    const { PALETTE } = global.KokuRig;
    const { x = 0, y = 0, scale = 1, facing = 1, tilt = 0, squashX = 1, squashY = 1, rightArm } = opts;
    const breath = Math.sin(t * 2.1) * 2.0;
    ctx.save();
    ctx.translate(x, y + breath);
    ctx.scale(scale * facing, scale);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);

    if (actionName === "lantern_inspect" && rightArm) {
      ctx.save();
      ctx.translate(rightArm.ex, rightArm.ey);
      ctx.strokeStyle = PALETTE.goldMid;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(0, 4);
      ctx.lineTo(0, 16);
      ctx.stroke();

      const glow = ctx.createRadialGradient(0, 38, 4, 0, 38, 42);
      glow.addColorStop(0, "rgba(255, 220, 140, 0.95)");
      glow.addColorStop(0.45, "rgba(235, 165, 65, 0.45)");
      glow.addColorStop(1, "rgba(235, 165, 65, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(0, 38, 42, 0, TAU);
      ctx.fill();

      ctx.fillStyle = "#FFE5A3";
      ctx.strokeStyle = PALETTE.goldMid;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.roundRect(-13, 18, 26, 36, 7);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = PALETTE.torsoMid;
      ctx.fillRect(-15, 14, 30, 6);
      ctx.fillRect(-14, 52, 28, 5);
      ctx.restore();
    } else if (actionName === "magnify_evidence" && rightArm) {
      // Hand at (rightArm.ex, rightArm.ey) grips the HANDLE center; lens extends UP-AND-LEFT!
      ctx.save();
      ctx.translate(rightArm.ex, rightArm.ey);
      ctx.rotate(rightArm.rot);
      // Brass handle (gripped right at y=0 by the hand!)
      ctx.fillStyle = PALETTE.goldSh;
      ctx.beginPath();
      ctx.roundRect(-4.5, -14, 9, 34, 4.5);
      ctx.fill();
      // Glass lens rim extending above handle (y = -34)
      ctx.fillStyle = "rgba(220, 238, 245, 0.25)";
      ctx.strokeStyle = PALETTE.goldMid;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(0, -34, 20, 0, TAU);
      ctx.fill();
      ctx.stroke();
      // Specular glass highlight
      ctx.strokeStyle = "rgba(255, 255, 255, 0.55)";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(0, -34, 14, Math.PI * 1.1, Math.PI * 1.45);
      ctx.stroke();
      ctx.restore();
    } else if (actionName === "unroll_scroll") {
      ctx.save();
      ctx.translate(0, -34);
      ctx.fillStyle = PALETTE.paper;
      ctx.strokeStyle = PALETTE.goldSh;
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.roundRect(-48, -22, 96, 48, 4);
      ctx.fill();
      ctx.stroke();

      [-48, 48].forEach((rx) => {
        ctx.fillStyle = "#5C3D28";
        ctx.beginPath();
        ctx.roundRect(rx - 5, -26, 10, 56, 4);
        ctx.fill();
      });

      ctx.strokeStyle = PALETTE.crimson;
      ctx.lineWidth = 2.2;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(-30, 8);
      ctx.quadraticCurveTo(-4, -10, 26, 4);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = PALETTE.crimson;
      ctx.beginPath();
      ctx.arc(26, 4, 4, 0, TAU);
      ctx.fill();
      ctx.restore();
    } else if (actionName === "point_warroom" && rightArm) {
      ctx.save();
      ctx.translate(rightArm.ex, rightArm.ey);
      ctx.rotate(rightArm.rot);
      ctx.strokeStyle = PALETTE.goldMid;
      ctx.lineWidth = 4;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-8, 0);
      ctx.lineTo(54, 0);
      ctx.stroke();
      ctx.fillStyle = PALETTE.crimson;
      ctx.beginPath();
      ctx.arc(54, 0, 4.5, 0, TAU);
      ctx.fill();
      ctx.restore();
    } else if (actionName === "seal_verdict" && rightArm) {
      // Wax-seal chronicle base on desk + golden stamp strictly locked to hand (rightArm.ex, rightArm.ey)!
      ctx.save();
      ctx.fillStyle = "#E8DEC8";
      ctx.strokeStyle = PALETTE.goldSh;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(88, 6, 44, 14, 4);
      ctx.fill();
      ctx.stroke();
      if ((opts.sealProgress || 0) > 0.85) {
        ctx.fillStyle = PALETTE.crimson;
        ctx.beginPath();
        ctx.arc(110, 12, 8, 0, TAU);
        ctx.fill();
      }
      ctx.restore();

      ctx.save();
      ctx.translate(rightArm.ex, rightArm.ey);
      ctx.rotate(rightArm.rot * 0.45);
      ctx.fillStyle = PALETTE.goldMid;
      ctx.beginPath();
      ctx.roundRect(-8, -28, 16, 36, 6);
      ctx.fill();
      ctx.fillStyle = PALETTE.crimson;
      ctx.fillRect(-12, 8, 24, 7);
      ctx.restore();
    }

    ctx.restore();
  }

  function play(ctx, t, opts = {}) {
    const actionName = opts.action || "idle";
    const fn = ACTIONS[actionName] || ACTIONS.idle;
    const pose = fn(t, opts);
    const merged = { ...pose, ...opts };
    global.KokuRig.drawBuddy(ctx, t, merged);

    if (merged.armsInFront) {
      if (opts.withProp !== false) drawActionProp(ctx, t, actionName, merged);
      global.KokuRig.drawFrontHoldingHands(ctx, t, merged);
    } else {
      if (opts.withProp !== false) drawActionProp(ctx, t, actionName, merged);
    }
  }

  global.KokuBuddy = {
    ACTIONS,
    play,
    drawActionProp,
  };
})(window);
