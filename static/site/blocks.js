/* 메인 첫 화면의 블록 지형 (캔버스)
   물결치듯 움직이고, 마우스 근처 블록이 솟으며, 누르면 파동이 퍼짐 */
(() => {
  const canvas = document.querySelector('.hero canvas');
  const ctx = canvas?.getContext('2d');
  if (!ctx) return;
  const hero = canvas.parentElement;
  let W, H, S, cols, rows, raf = 0, visible = true;
  const pointer = { x: 0, y: 0, power: 0, target: 0 };
  let waves = [];
  const born = performance.now();

  const resize = () => {
    const dpr = Math.min(devicePixelRatio || 1, 1.5);
    W = canvas.clientWidth; H = canvas.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    S = Math.max(17, Math.min(32, W / 44));          // 블록 반쪽 너비
    cols = Math.ceil(W / (S * 2)) + 2;
    rows = Math.ceil(H / (S * .5)) + 5;
  };

  const face = (color, ...p) => {
    ctx.fillStyle = ctx.strokeStyle = color;
    ctx.beginPath();
    ctx.moveTo(p[0], p[1]);
    for (let i = 2; i < p.length; i += 2) ctx.lineTo(p[i], p[i + 1]);
    ctx.closePath(); ctx.fill(); ctx.stroke();
  };

  const draw = now => {
    const moving = window.motion.on();
    const t = moving ? now / 1000 : 2;
    const age = moving ? (now - born) / 1000 : 99;
    pointer.power += (pointer.target - pointer.power) * .07;
    waves = waves.filter(w => t - w.t < 3);
    ctx.clearRect(0, 0, W, H);
    ctx.lineWidth = .6;
    const half = S / 2, top = H * .3;

    // 뒤쪽 줄부터 앞쪽 줄 순서로 그려 자연스럽게 겹치게 함
    for (let r = 0; r < rows; r++) {
      const y0 = top + r * half;
      const depth = Math.min(1, r / (rows * .62));   // 0: 멀리(연함) → 1: 가까이(진함)
      for (let c = 0; c < cols; c++) {
        const x = c * S * 2 + (r % 2 ? S : 0) - S;
        let h = Math.sin(x * .0075 + t * .75) * 15 + Math.sin(y0 * .021 - t * .95 + x * .0032) * 12 + Math.sin((x + y0 * 2) * .013 + t * .5) * 7;
        const dx = x - pointer.x, dy = (y0 - pointer.y) * 1.8;
        h += Math.exp(-(dx * dx + dy * dy) / 13000) * 58 * pointer.power;
        for (const w of waves) {
          const d = Math.hypot(x - w.x, (y0 - w.y) * 1.8), a = t - w.t;
          h += Math.exp(-(((d - a * 430) / 62) ** 2)) * 46 * (1 - a / 3);
        }
        // 처음에는 가운데부터 차례로 솟아오름
        const grow = Math.max(0, Math.min(1, (age - .25 - Math.abs(x - W / 2) / W * 1.1 - (1 - depth) * .35) / .9));
        if (!grow) continue;
        const ease = 1 - (1 - grow) ** 4;
        const y = y0 - h * ease + (1 - ease) * 130;
        const lift = Math.max(-1, Math.min(1, h / 42));

        ctx.globalAlpha = ease * (.12 + depth * .88);
        const hue = 206 - lift * 8, light = 47 + lift * 15;
        const side = S * 1.15 + 34;
        face(`hsl(${hue} 92% ${light}%)`, x, y - half, x + S, y, x, y + half, x - S, y);
        face(`hsl(${hue + 4} 92% ${light * .68}%)`, x - S, y, x, y + half, x, y + half + side, x - S, y + side);
        face(`hsl(${hue + 6} 93% ${light * .5}%)`, x + S, y, x, y + half, x, y + half + side, x + S, y + side);
      }
    }
    ctx.globalAlpha = 1;
    raf = moving && visible && !document.hidden ? requestAnimationFrame(draw) : 0;
  };
  const start = () => { if (!raf) raf = requestAnimationFrame(draw); };

  const locate = e => {
    const r = canvas.getBoundingClientRect();
    pointer.x = e.clientX - r.left; pointer.y = e.clientY - r.top;
  };
  hero.addEventListener('pointermove', e => { locate(e); pointer.target = pointer.y > -40 ? 1 : 0; });
  hero.addEventListener('pointerleave', () => { pointer.target = 0; });
  hero.addEventListener('pointerdown', e => {
    locate(e);
    if (e.target.closest('a, button, [contenteditable]') || !window.motion.on()) return;
    waves = [...waves.slice(-3), { x: pointer.x, y: pointer.y, t: performance.now() / 1000 }];
  });

  // 화면 밖이거나 탭이 숨겨지면 멈춰 배터리를 아낌
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) start(); }).observe(canvas);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) start(); });
  addEventListener('motionchange', start);
  new ResizeObserver(() => { resize(); start(); }).observe(canvas);
  resize();
  start();
})();
