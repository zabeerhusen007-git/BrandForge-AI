import React, { useEffect, useRef } from 'react';

const PETAL_COLORS = [
  'rgba(242, 135, 173, 0.82)', // clear sakura pink
  'rgba(247, 168, 198, 0.85)', // soft blush blossom
  'rgba(233, 106, 152, 0.68)', // delicate rose accent
  'rgba(244, 148, 184, 0.82)', // warm cherry petal
];

function createBlossom(width, height, startAtTop = false) {
  const isFlower = Math.random() < 0.65;
  const size = isFlower ? 11 + Math.random() * 7 : 8 + Math.random() * 6;
  return {
    x: Math.random() * width,
    y: startAtTop ? -24 - Math.random() * 90 : Math.random() * height,
    baseSpeedY: 16 + Math.random() * 18, // calm slow descent (px/sec)
    vx: 0,
    vy: 0,
    swayAmp: 12 + Math.random() * 16,
    swayFreq: 0.4 + Math.random() * 0.55,
    phase: Math.random() * Math.PI * 2,
    rotation: Math.random() * Math.PI * 2,
    rotSpeed: (Math.random() - 0.5) * 0.55,
    vRot: 0,
    tilt: Math.random() * Math.PI * 2,
    tiltSpeed: 0.65 + Math.random() * 0.85,
    size,
    isFlower,
    color: PETAL_COLORS[Math.floor(Math.random() * PETAL_COLORS.length)],
  };
}

function drawPetal(ctx, b) {
  ctx.save();
  ctx.translate(b.x, b.y);
  ctx.rotate(b.rotation);
  const scaleY = 0.55 + 0.45 * Math.abs(Math.cos(b.tilt));
  ctx.scale(1, scaleY);

  ctx.fillStyle = b.color;
  ctx.strokeStyle = 'rgba(219, 85, 134, 0.22)';
  ctx.lineWidth = 0.7;
  if (b.isFlower) {
    // Minimal 5-petal sakura blossom
    const r = b.size * 0.62;
    for (let i = 0; i < 5; i++) {
      ctx.save();
      ctx.rotate((i * Math.PI * 2) / 5);
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.bezierCurveTo(-r * 0.68, -r * 0.6, -r * 0.48, -r * 1.48, 0, -r * 1.56);
      ctx.bezierCurveTo(r * 0.48, -r * 1.48, r * 0.68, -r * 0.6, 0, 0);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
    ctx.beginPath();
    ctx.arc(0, 0, b.size * 0.17, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(200, 112, 70, 0.58)';
    ctx.fill();
  } else {
    // Single notched cherry-blossom petal
    const s = b.size;
    ctx.beginPath();
    ctx.moveTo(0, s * 0.65);
    ctx.bezierCurveTo(-s * 0.85, s * 0.25, -s * 0.75, -s * 0.75, -s * 0.12, -s * 0.9);
    ctx.lineTo(0, -s * 0.68);
    ctx.lineTo(s * 0.12, -s * 0.9);
    ctx.bezierCurveTo(s * 0.75, -s * 0.75, s * 0.85, s * 0.25, 0, s * 0.65);
    ctx.fill();
    ctx.stroke();
  }
  ctx.restore();
}

export default function BlossomCanvas({ isEnabled = true }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!isEnabled) return undefined;
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext('2d');
    if (!ctx) return undefined;

    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

    let width = window.innerWidth;
    let height = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    // Minimal sparse count so the UI stays calm and uncluttered
    const count = Math.min(22, Math.max(12, Math.round(width / 80)));
    const blossoms = Array.from({ length: count }, () =>
      createBlossom(width, height, false)
    );

    const pointer = { x: -9999, y: -9999, vx: 0, vy: 0, active: false };
    let lastPX = 0;
    let lastPY = 0;

    const updatePointer = (clientX, clientY, boost = 1) => {
      if (pointer.active) {
        pointer.vx = Math.max(-35, Math.min(35, (clientX - lastPX) * boost));
        pointer.vy = Math.max(-35, Math.min(35, (clientY - lastPY) * boost));
      }
      pointer.x = clientX;
      pointer.y = clientY;
      pointer.active = true;
      lastPX = clientX;
      lastPY = clientY;
    };

    const onPointerMove = (e) => updatePointer(e.clientX, e.clientY, 0.7);
    const onPointerDown = (e) => {
      updatePointer(e.clientX, e.clientY, 1.5);
      // Gentle outward burst on tap/touch
      for (const b of blossoms) {
        const dx = b.x - e.clientX;
        const dy = b.y - e.clientY;
        const dist = Math.hypot(dx, dy);
        if (dist > 0 && dist < 150) {
          const force = (1 - dist / 150) * 125;
          b.vx += (dx / dist) * force;
          b.vy += (dy / dist) * force * 0.75;
          b.vRot += (dx > 0 ? 1 : -1) * 2.4;
        }
      }
    };
    const onTouchMove = (e) => {
      const t = e.touches?.[0];
      if (t) updatePointer(t.clientX, t.clientY, 0.9);
    };
    const onPointerLeave = () => {
      pointer.active = false;
    };

    window.addEventListener('pointermove', onPointerMove, { passive: true });
    window.addEventListener('pointerdown', onPointerDown, { passive: true });
    window.addEventListener('touchmove', onTouchMove, { passive: true });
    window.addEventListener('mouseleave', onPointerLeave, { passive: true });
    window.addEventListener('resize', resize, { passive: true });

    let rafId = 0;
    let prevTime = performance.now();
    const motionScale = prefersReduced ? 0.6 : 1.0;

    const frame = (now) => {
      const dt = Math.min(0.05, Math.max(0.001, (now - prevTime) / 1000)) * motionScale;
      prevTime = now;

      ctx.clearRect(0, 0, width, height);

      const tSec = now * 0.001;
      const drag = Math.pow(0.08, dt);

      for (const b of blossoms) {
        // Gentle hover/touch repulsion physics
        if (pointer.active) {
          const dx = b.x - pointer.x;
          const dy = b.y - pointer.y;
          const distSq = dx * dx + dy * dy;
          const radius = 120;
          if (distSq > 0.5 && distSq < radius * radius) {
            const dist = Math.sqrt(distSq);
            const falloff = 1 - dist / radius;
            const push = falloff * 240 * dt;
            b.vx += (dx / dist) * push + pointer.vx * falloff * 1.4 * dt;
            b.vy += (dy / dist) * push * 0.75 + pointer.vy * falloff * 1.2 * dt;
            b.vRot += (dx >= 0 ? 1 : -1) * falloff * 3.8 * dt;
          }
        }

        // Smooth air damping on interaction impulse
        b.vx *= drag;
        b.vy *= drag;
        b.vRot *= drag;

        const swayVx = Math.cos(tSec * b.swayFreq + b.phase) * b.swayAmp;
        b.x += (swayVx + b.vx) * dt;
        b.y += (b.baseSpeedY + b.vy) * dt;
        b.rotation += (b.rotSpeed + b.vRot) * dt;
        b.tilt += b.tiltSpeed * dt;

        if (b.y > height + 30) {
          const reset = createBlossom(width, height, true);
          Object.assign(b, reset);
        }
        if (b.x < -30) b.x = width + 25;
        if (b.x > width + 30) b.x = -25;

        drawPetal(ctx, b);
      }

      pointer.vx *= 0.85;
      pointer.vy *= 0.85;
      rafId = window.requestAnimationFrame(frame);
    };

    // Draw initial frame synchronously so blossoms appear immediately on mount
    ctx.clearRect(0, 0, width, height);
    for (const b of blossoms) drawPetal(ctx, b);
    rafId = window.requestAnimationFrame(frame);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('touchmove', onTouchMove);
      window.removeEventListener('mouseleave', onPointerLeave);
      window.removeEventListener('resize', resize);
    };
  }, [isEnabled]);

  if (!isEnabled) return null;

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 1,
        pointerEvents: 'none',
      }}
    />
  );
}
