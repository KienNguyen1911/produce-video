/**
 * Focus Buddy — Data-driven Action & Expression Presets
 * Add new actions here without modifying core rig.js.
 */
(function (global) {
  const TAU = Math.PI * 2;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const o3 = (p) => 1 - (1 - p) ** 3;
  const io2 = (p) => (p < 0.5 ? 2 * p * p : 1 - (-2 * p + 2) ** 2 / 2);

  const ARM_REST_L = { cx: -102, cy: -52, ex: -115, ey: -18, rot: 0.4 };
  const ARM_REST_R = { cx: 102, cy: -52, ex: 115, ey: -18, rot: -0.4 };

  const ACTIONS = {
    idle(t, opts = {}) {
      return {
        mood: opts.mood || "calm_happy",
        tilt: Math.sin(t * 1.8) * 0.03,
        lookX: opts.lookX ?? 0,
        lookY: opts.lookY ?? 0,
        leftArm: ARM_REST_L,
        rightArm: ARM_REST_R,
      };
    },

    wave(t, opts = {}) {
      const wave = Math.sin(t * 7.5) * 0.25;
      return {
        mood: opts.mood || "calm_happy",
        tilt: -0.04,
        lookX: opts.lookX ?? -0.2,
        lookY: opts.lookY ?? -0.1,
        leftArm: ARM_REST_L,
        rightArm: { cx: 112, cy: -95, ex: 132, ey: -135 + wave * 28, rot: -0.7 + wave },
      };
    },

    slap_card(t, opts = {}) {
      const { lerpArm } = global.FocusRig;
      const startAt = opts.startAt || 0;
      const windUp = io2(seg(t, startAt, startAt + 0.35));
      const slap = o3(seg(t, startAt + 0.35, startAt + 0.7));
      const settle = o3(seg(t, startAt + 0.7, startAt + 1.2));

      const armWind = { cx: 80, cy: -25, ex: 75, ey: -5, rot: 0.4 };
      const armHit = { cx: 145, cy: -135, ex: 185, ey: -165, rot: -1.1 };
      let rightArm = ARM_REST_R;
      if (windUp > 0 && slap === 0) rightArm = lerpArm(ARM_REST_R, armWind, windUp);
      else if (slap > 0 && settle === 0) rightArm = lerpArm(armWind, armHit, slap);
      else if (settle > 0) rightArm = lerpArm(armHit, ARM_REST_R, settle);

      return {
        mood: slap > 0.1 ? "determined" : "anxious",
        tilt: windUp * 0.14 - slap * 0.28 + settle * 0.14,
        squashX: 1 + windUp * 0.1 - slap * 0.14 + settle * 0.04,
        squashY: 1 - windUp * 0.1 + slap * 0.14 - settle * 0.04,
        lookX: 0.55,
        leftArm: ARM_REST_L,
        rightArm,
      };
    },

    run_cycle(t, opts = {}) {
      const speed = opts.speed || 14;
      const runPhase = t * speed;
      const swing = Math.sin(runPhase);
      return {
        mood: opts.mood || "determined",
        tilt: 0.16,
        runPhase,
        squashX: 1.04,
        squashY: 0.96,
        lookX: 0.5,
        leftArm: { cx: -105, cy: -65, ex: -115 - swing * 30, ey: -35 + swing * 20, rot: 0.5 },
        rightArm: { cx: 105, cy: -65, ex: 115 + swing * 30, ey: -35 - swing * 20, rot: -0.5 },
      };
    },

    jogging(t, opts = {}) {
      const speed = opts.speed || 10;
      const runPhase = t * speed;
      const swing = Math.sin(runPhase);
      return {
        mood: opts.mood || "calm_happy",
        tilt: 0.1,
        runPhase,
        squashX: 1.03,
        squashY: 0.97,
        lookX: 0.4,
        leftArm: { cx: -95, cy: -58, ex: -100 - swing * 24, ey: -32 + swing * 16, rot: 0.4 },
        rightArm: { cx: 95, cy: -58, ex: 100 + swing * 24, ey: -32 - swing * 16, rot: -0.4 },
      };
    },

    push_object(t, opts = {}) {
      return {
        mood: opts.mood || "determined",
        tilt: 0.22,
        squashX: 0.94,
        squashY: 1.06,
        lookX: 0.7,
        rightArm: { cx: 120, cy: -95, ex: 142, ey: -82, rot: 1.5 },
        leftArm: { cx: 90, cy: -85, ex: 120, ey: -72, rot: 1.5 },
      };
    },

    focus_work(t, opts = {}) {
      const write = Math.sin(t * 6.5) * 0.08;
      return {
        mood: opts.mood || "deep_focus",
        tilt: 0.05,
        lookX: opts.lookX ?? 0.35,
        lookY: opts.lookY ?? 0.25,
        leftArm: { cx: -85, cy: -48, ex: -68, ey: -18, rot: 0.25 },
        rightArm: { cx: 95, cy: -50, ex: 112 + write * 35, ey: -26 + write * 20, rot: -0.35 + write },
      };
    },

    scroll_phone(t, opts = {}) {
      const swipe = Math.sin(t * 9.0) * 14;
      return {
        mood: opts.mood || "distracted",
        tilt: 0.06,
        lookX: 0.25,
        lookY: 0.35,
        leftArm: { cx: -82, cy: -45, ex: -10, ey: -48, rot: 0.2 },
        rightArm: { cx: 95, cy: -48, ex: 42, ey: -44 + swipe, rot: -0.5 },
      };
    },

    read_book(t, opts = {}) {
      const scan = Math.sin(t * 2.2) * 0.35;
      return {
        mood: opts.mood || "deep_focus",
        tilt: 0.04,
        lookX: scan,
        lookY: 0.32,
        leftArm: { cx: -84, cy: -46, ex: -46, ey: -34, rot: 0.3 },
        rightArm: { cx: 84, cy: -46, ex: 46, ey: -34, rot: -0.3 },
      };
    },

    brew_tea(t, opts = {}) {
      const sip = Math.sin(t * 2.6) * 10;
      return {
        mood: opts.mood || "calm_happy",
        tilt: -0.03,
        lookX: 0.2,
        lookY: 0.1,
        leftArm: ARM_REST_L,
        rightArm: { cx: 96, cy: -58, ex: 72, ey: -46 + sip, rot: -0.4 },
      };
    },

    wait_bored(t, opts = {}) {
      const tap = Math.sin(t * 8.0) * 0.06;
      return {
        mood: opts.mood || "tired",
        tilt: -0.05 + tap,
        lookX: Math.sin(t * 1.5) * 0.5,
        lookY: -0.1,
        leftArm: { cx: -90, cy: -52, ex: -78, ey: -24, rot: 0.3 },
        rightArm: { cx: 90, cy: -52, ex: 78, ey: -24, rot: -0.3 },
      };
    },

    adjust_glasses(t, opts = {}) {
      const nudge = Math.sin(t * 3.5) * 2.2;
      return {
        mood: opts.mood || "deep_focus",
        tilt: -0.025,
        lookX: opts.lookX ?? 0.2,
        lookY: opts.lookY ?? -0.05,
        glassesGlint: true,
        glassesSlip: nudge * 0.35,
        leftArm: ARM_REST_L,
        rightArm: { cx: 112, cy: -86, ex: 57, ey: -90 + nudge, rot: -0.6 },
      };
    },

    contemplate(t, opts = {}) {
      const sway = Math.sin(t * 1.6) * 0.025;
      return {
        mood: opts.mood || "deep_focus",
        tilt: 0.03 + sway,
        lookX: opts.lookX ?? -0.35,
        lookY: opts.lookY ?? -0.22,
        leftArm: ARM_REST_L,
        rightArm: { cx: 96, cy: -62, ex: 32, ey: -54, rot: -0.45 },
      };
    },
  };

  /**
   * Draw prop held by Focus Buddy for storytelling actions
   */
  function drawActionProp(ctx, t, actionName, opts = {}) {
    const { PALETTE } = global.FocusRig;
    const { x = 0, y = 0, scale = 1, facing = 1 } = opts;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale * facing, scale);

    if (actionName === "scroll_phone") {
      // Glowing smartphone held in front
      ctx.save();
      ctx.translate(20, -56);
      ctx.rotate(-0.12);
      ctx.fillStyle = "#202D2B";
      ctx.beginPath();
      ctx.roundRect(-22, -38, 44, 76, 9);
      ctx.fill();
      ctx.fillStyle = "#8ECAE6";
      ctx.beginPath();
      ctx.roundRect(-17, -31, 34, 62, 5);
      ctx.fill();
      // Subtle screen glow ray
      ctx.fillStyle = "rgba(142, 202, 230, 0.22)";
      ctx.beginPath();
      ctx.moveTo(-17, -31);
      ctx.lineTo(-48, -95);
      ctx.lineTo(15, -95);
      ctx.lineTo(17, -31);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    } else if (actionName === "read_book") {
      // Open warm paper book held with both mittens
      ctx.save();
      ctx.translate(0, -38);
      ctx.fillStyle = PALETTE.terracotta;
      ctx.strokeStyle = PALETTE.ink;
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.roundRect(-52, -26, 104, 58, 8);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = PALETTE.paper;
      ctx.beginPath();
      ctx.roundRect(-45, -21, 43, 48, 4);
      ctx.roundRect(2, -21, 43, 48, 4);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    } else if (actionName === "brew_tea") {
      // Warm terracotta mug with rising steam curls
      const sip = Math.sin(t * 2.6) * 10;
      ctx.save();
      ctx.translate(82, -46 + sip);
      ctx.fillStyle = PALETTE.terracotta;
      ctx.strokeStyle = PALETTE.ink;
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.roundRect(-18, -18, 36, 36, 8);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = "rgba(85, 107, 104, 0.55)";
      ctx.lineWidth = 3.5;
      ctx.lineCap = "round";
      [-6, 6].forEach((sx, i) => {
        const w = Math.sin(t * 4.5 + i * 2) * 5;
        ctx.beginPath();
        ctx.moveTo(sx, -24);
        ctx.quadraticCurveTo(sx + w, -38, sx - w, -52);
        ctx.stroke();
      });
      ctx.restore();
    } else if (actionName === "focus_work") {
      // Fountain pen + small notebook on desk
      const write = Math.sin(t * 6.5) * 0.08;
      ctx.save();
      ctx.translate(115 + write * 35, -18 + write * 20);
      ctx.rotate(-0.45);
      ctx.fillStyle = PALETTE.amber;
      ctx.strokeStyle = PALETTE.ink;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.roundRect(-5, -34, 10, 42, 4);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    ctx.restore();
  }

  function play(ctx, t, opts = {}) {
    const actionName = opts.action || "idle";
    const fn = ACTIONS[actionName] || ACTIONS.idle;
    const pose = fn(t, opts);
    global.FocusRig.drawBuddy(ctx, t, { ...pose, ...opts });
    drawActionProp(ctx, t, actionName, opts);
  }

  global.FocusBuddy = {
    ACTIONS,
    ARM_REST_L,
    ARM_REST_R,
    play,
  };
})(window);
