/**
 * Yohaku-kun (余白くん) — CH02 Finance Action & Prop Presets (v2.0 · 3-View & Hand-Locked Props)
 */
(function (global) {
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const o3 = (p) => 1 - (1 - p) ** 3;
  const io2 = (p) => (p < 0.5 ? 2 * p * p : 1 - (-2 * p + 2) ** 2 / 2);

  const ARM_REST_L = { cx: -92, cy: -54, ex: -102, ey: -26, rot: 0.35 };
  const ARM_REST_R = { cx: 92, cy: -54, ex: 102, ey: -26, rot: -0.35 };

  const ACTIONS = {
    idle(t, opts = {}) {
      return {
        view: opts.view || "front",
        mood: opts.mood || "calm_happy",
        tilt: Math.sin(t * 1.7) * 0.025,
        lookX: opts.lookX ?? 0,
        lookY: opts.lookY ?? 0,
        leftArm: ARM_REST_L,
        rightArm: ARM_REST_R,
      };
    },

    wave(t, opts = {}) {
      const w = Math.sin(t * 7.2) * 0.26;
      return {
        view: "front",
        mood: opts.mood || "calm_happy",
        happyEyes: opts.happyEyes ?? true,
        tilt: -0.04,
        lookX: opts.lookX ?? -0.15,
        lookY: opts.lookY ?? -0.05,
        leftArm: ARM_REST_L,
        rightArm: { cx: 102, cy: -96, ex: 118, ey: -136 + w * 22, rot: -0.7 + w },
      };
    },

    adjust_glasses(t, opts = {}) {
      const nudge = Math.sin(t * 3.4) * 2.5;
      return {
        view: "front",
        mood: opts.mood || "deep_focus",
        glasses: true,
        glassesGlint: true,
        glassesSlip: nudge * 0.35,
        tilt: -0.03,
        lookX: opts.lookX ?? 0.2,
        lookY: opts.lookY ?? -0.05,
        leftArm: ARM_REST_L,
        rightArm: { cx: 108, cy: -88, ex: 54, ey: -96 + nudge, rot: -0.55 },
      };
    },

    inspect_report(t, opts = {}) {
      const scan = Math.sin(t * 2.2) * 0.3;
      const bob = Math.sin(t * 2.3) * 1.8;
      return {
        view: "front",
        armsInFront: true,
        mood: opts.mood || "deep_focus",
        glasses: opts.glasses ?? true,
        glassesGlint: true,
        tilt: 0.02,
        lookX: scan,
        lookY: 0.22,
        // Both arms visibly grip left & right edges of report in front!
        leftArm: { cx: -86, cy: -42, ex: -50, ey: -38 + bob, rot: 0.25 },
        rightArm: { cx: 86, cy: -42, ex: 50, ey: -38 + bob, rot: -0.25 },
      };
    },

    count_bills(t, opts = {}) {
      const riffle = Math.sin(t * 6.5) * 4;
      return {
        view: "front",
        armsInFront: true,
        mood: opts.mood || "determined",
        tilt: 0.02,
        lookX: 0.15,
        lookY: 0.2,
        // Both arms visibly grip left & right sides of the 1万円札 bundle!
        leftArm: { cx: -86, cy: -42, ex: -48, ey: -40, rot: 0.2 },
        rightArm: { cx: 86, cy: -42, ex: 48, ey: -40 + riffle, rot: -0.25 },
      };
    },

    stamp_trap(t, opts = {}) {
      const { lerpArm } = global.YohakuRig;
      const startAt = opts.startAt || 0;
      const lift = io2(seg(t, startAt, startAt + 0.35));
      const slam = o3(seg(t, startAt + 0.35, startAt + 0.62));
      const settle = o3(seg(t, startAt + 0.62, startAt + 1.15));

      const upArm = { cx: 112, cy: -116, ex: 120, ey: -148, rot: -0.45 };
      const downArm = { cx: 108, cy: -44, ex: 118, ey: -8, rot: 0.08 };
      let rightArm = downArm;
      if (lift > 0 && slam === 0) rightArm = lerpArm(ARM_REST_R, upArm, lift);
      else if (slam > 0 && settle === 0) rightArm = lerpArm(upArm, downArm, slam);
      else if (settle > 0) rightArm = lerpArm(downArm, { cx: 106, cy: -52, ex: 114, ey: -14, rot: 0.02 }, settle);

      return {
        view: "front",
        mood: slam > 0.2 ? "determined" : "deep_focus",
        glasses: opts.glasses ?? true,
        tilt: -lift * 0.08 + slam * 0.12 - settle * 0.05,
        squashX: 1 - lift * 0.06 + slam * 0.12 - settle * 0.06,
        squashY: 1 + lift * 0.06 - slam * 0.12 + settle * 0.06,
        lookX: 0.4,
        lookY: 0.15,
        leftArm: ARM_REST_L,
        rightArm,
        stampProgress: slam,
      };
    },

    crash_shock(t, opts = {}) {
      const shake = Math.sin(t * 14) * 0.03;
      return {
        view: "front",
        mood: "shocked",
        tilt: -0.09 + shake,
        squashX: 0.94,
        squashY: 1.07,
        lookX: opts.lookX ?? -0.2,
        lookY: -0.25,
        leftArm: { cx: -102, cy: -102, ex: -116, ey: -136, rot: 0.7 },
        rightArm: { cx: 102, cy: -102, ex: 116, ey: -136, rot: -0.7 },
      };
    },

    compound_chill(t, opts = {}) {
      const sip = Math.sin(t * 2.4) * 8;
      return {
        view: "front",
        mood: "calm_happy",
        happyEyes: true,
        tilt: -0.025,
        lookX: 0.25,
        lookY: -0.05,
        leftArm: ARM_REST_L,
        rightArm: { cx: 94, cy: -60, ex: 74, ey: -50 + sip, rot: -0.35 },
      };
    },

    think_calc(t, opts = {}) {
      const sway = Math.sin(t * 1.5) * 0.03;
      return {
        view: "front",
        mood: opts.mood || "deep_focus",
        glasses: opts.glasses ?? false,
        tilt: 0.06 + sway,
        lookX: -0.25,
        lookY: -0.25,
        leftArm: ARM_REST_L,
        rightArm: { cx: 92, cy: -62, ex: 34, ey: -74, rot: -0.5 },
      };
    },

    push_chart(t, opts = {}) {
      // Side profile leaning forward (+X) pressing BOTH hands against a rising gold bar!
      const strain = Math.sin(t * 6.0) * 2.0;
      return {
        view: "side",
        facing: opts.facing ?? 1,
        mood: "determined",
        tilt: 0.16,
        squashX: 0.96,
        squashY: 1.04,
        leftArm: { cx: 46, cy: -84, ex: 84 + strain, ey: -84, rot: 0.1 },
        rightArm: { cx: 48, cy: -60, ex: 84 + strain, ey: -56, rot: 0.1 },
      };
    },

    run_cycle(t, opts = {}) {
      // True Side Profile facing direction of travel!
      const speed = opts.speed || 8.5;
      const runPhase = t * speed;
      const swing = Math.sin(runPhase);
      return {
        view: "side",
        facing: opts.facing ?? 1,
        mood: opts.mood || "determined",
        tilt: 0.16,
        runPhase,
        squashX: 1.03,
        squashY: 0.97,
        leftArm: { cx: 10 + swing * 24, cy: -42, ex: 6 + swing * 36, ey: -24 - Math.max(0, swing) * 6, rot: -0.25 },
        rightArm: { cx: 10 - swing * 24, cy: -42, ex: 6 - swing * 36, ey: -24 - Math.max(0, -swing) * 6, rot: 0.25 },
      };
    },

    watch_back(t, opts = {}) {
      // True Back View looking toward chart/window behind
      return {
        view: "back",
        tilt: Math.sin(t * 1.4) * 0.02,
        leftArm: ARM_REST_L,
        rightArm: ARM_REST_R,
      };
    },

    celebrate_margin(t, opts = {}) {
      const bounce = Math.abs(Math.sin(t * 5.0)) * 0.04;
      return {
        view: "front",
        mood: "calm_happy",
        happyEyes: true,
        tilt: 0,
        squashX: 1 + bounce,
        squashY: 1 - bounce,
        lookX: 0,
        lookY: -0.15,
        leftArm: { cx: -104, cy: -100, ex: -120, ey: -138, rot: 0.65 },
        rightArm: { cx: 104, cy: -100, ex: 120, ey: -138, rot: -0.65 },
      };
    },
  };

  function drawActionProp(ctx, t, actionName, opts = {}) {
    const { PALETTE } = global.YohakuRig;
    const { x = 0, y = 0, scale = 1, facing = 1, tilt = 0, squashX = 1, squashY = 1, rightArm } = opts;
    const breath = Math.sin(t * 2.3) * 2.2;
    ctx.save();
    ctx.translate(x, y + breath);
    ctx.scale(scale * facing, scale);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);

    if (actionName === "inspect_report") {
      const bob = Math.sin(t * 2.3) * 1.8;
      ctx.save();
      ctx.translate(0, -40 + bob);
      ctx.fillStyle = PALETTE.paper;
      ctx.strokeStyle = PALETTE.inkSoft;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.roundRect(-48, -28, 96, 62, 6);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = PALETTE.crimson;
      ctx.fillRect(-38, -20, 32, 6);
      ctx.fillStyle = PALETTE.inkSoft;
      ctx.fillRect(0, -20, 38, 4);
      ctx.fillStyle = PALETTE.bodyMid;
      ctx.fillRect(-34, 8, 12, 16);
      ctx.fillRect(-14, 0, 12, 24);
      ctx.fillStyle = PALETTE.crimson;
      ctx.fillRect(6, -8, 12, 32);
      ctx.fillStyle = PALETTE.inkSoft;
      ctx.fillRect(26, 4, 12, 20);
      ctx.restore();
    } else if (actionName === "count_bills") {
      ctx.save();
      ctx.translate(0, -42);
      ctx.rotate(-0.05);
      for (let i = 2; i >= 0; i--) {
        ctx.fillStyle = i === 0 ? "#EFE8D6" : "#DFD5BF";
        ctx.strokeStyle = PALETTE.inkSoft;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.roundRect(-44 + i * 3, -22 + i * 3, 88, 42, 4);
        ctx.fill();
        ctx.stroke();
      }
      ctx.fillStyle = PALETTE.bodyMid;
      ctx.fillRect(-10, -22, 20, 42);
      ctx.font = '700 11px "IBM Plex Mono", monospace';
      ctx.fillStyle = PALETTE.ink;
      ctx.textAlign = "center";
      ctx.fillText("1万", 0, 3);
      ctx.restore();
    } else if (actionName === "stamp_trap" && rightArm) {
      // Stamp pad on table + wooden Hanko stamp strictly locked to hand (rightArm.ex, rightArm.ey)!
      ctx.save();
      ctx.fillStyle = "#E8E0D0";
      ctx.strokeStyle = PALETTE.inkSoft;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(96, 2, 44, 14, 4);
      ctx.fill();
      ctx.stroke();
      if ((opts.stampProgress || 0) > 0.85) {
        ctx.fillStyle = PALETTE.crimson;
        ctx.fillRect(106, 4, 24, 5);
      }
      ctx.restore();

      ctx.save();
      ctx.translate(rightArm.ex, rightArm.ey);
      ctx.rotate(rightArm.rot * 0.45);
      ctx.fillStyle = "#8C5230";
      ctx.strokeStyle = PALETTE.inkSoft;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.roundRect(-8, -28, 16, 36, 6);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = PALETTE.crimson;
      ctx.fillRect(-12, 8, 24, 7);
      ctx.restore();
    } else if (actionName === "push_chart") {
      // Rising growth chart pillar right in front of hands (+X)
      const strain = Math.sin(t * 6.0) * 2.0;
      ctx.save();
      ctx.translate(88 + strain, 16);
      ctx.fillStyle = "#2E2A26";
      ctx.beginPath();
      ctx.roundRect(0, -142, 48, 142, 8);
      ctx.fill();
      ctx.fillStyle = PALETTE.bodyMid;
      ctx.beginPath();
      ctx.roundRect(6, -134, 36, 128, 5);
      ctx.fill();
      // Upward arrow glyph on bar
      ctx.fillStyle = PALETTE.paper;
      ctx.font = '800 18px "Segoe UI", sans-serif';
      ctx.textAlign = "center";
      ctx.fillText("↑", 24, -104);
      ctx.restore();
    } else if (actionName === "compound_chill" && rightArm) {
      ctx.save();
      ctx.translate(rightArm.ex + 4, rightArm.ey - 2);
      ctx.fillStyle = PALETTE.inkSoft;
      ctx.beginPath();
      ctx.roundRect(-13, -13, 26, 28, 6);
      ctx.fill();
      ctx.strokeStyle = PALETTE.inkSoft;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.arc(13, 0, 7, -Math.PI * 0.5, Math.PI * 0.5);
      ctx.stroke();
      ctx.strokeStyle = "rgba(20,18,16,0.28)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(-4, -18);
      ctx.quadraticCurveTo(-8, -30, -2, -38);
      ctx.moveTo(5, -18);
      ctx.quadraticCurveTo(9, -30, 3, -38);
      ctx.stroke();
      ctx.restore();
    }

    ctx.restore();
  }

  function play(ctx, t, opts = {}) {
    const actionName = opts.action || "idle";
    const fn = ACTIONS[actionName] || ACTIONS.idle;
    const pose = fn(t, opts);
    const merged = { ...pose, ...opts };
    global.YohakuRig.drawBuddy(ctx, t, merged);

    if (merged.armsInFront) {
      if (opts.withProp !== false) drawActionProp(ctx, t, actionName, merged);
      global.YohakuRig.drawFrontHoldingHands(ctx, t, merged);
    } else {
      if (opts.withProp !== false) drawActionProp(ctx, t, actionName, merged);
    }
  }

  global.YohakuBuddy = {
    ACTIONS,
    play,
    drawActionProp,
  };
})(window);
