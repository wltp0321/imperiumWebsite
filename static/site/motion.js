/* 움직임 담당. 외부 라이브러리 없음. 스타일은 motion.css */
(() => {
  const root = document.documentElement;
  const on = () => root.classList.contains('motion');
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const mouse = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const unfinished = new Set();  // 글자를 잠시 바꾸는 효과를 즉시 끝내는 함수들

  // --- 1. 스크롤 등장. 끝나면 속성을 지워 원래 스타일로 되돌림 ---
  const watch = (items, show, options) => {
    const io = new IntersectionObserver(list => {
      list.filter(e => e.isIntersecting).forEach((e, i) => { io.unobserve(e.target); show(e.target, i); });
    }, options);
    items.forEach(el => io.observe(el));
  };
  if (on()) {
    watch($$('[data-anim], [data-stagger]'), (el, i) => {
      if (el.dataset.anim !== undefined) el.style.setProperty('--i', Math.min(i, 6));
      el.classList.add('in');
      setTimeout(() => {
        el.removeAttribute('data-anim'); el.removeAttribute('data-stagger');
        el.classList.remove('in'); el.style.removeProperty('--i');
      }, 1900);
    }, { rootMargin: '0px 0px -7% 0px' });
  }

  // --- 2. 큰 제목을 글자 단위로 나눠 등장시킨 뒤 원래 글자로 복원 ---
  const title = document.querySelector('.hero h1 .pre');
  if (title && on()) {
    const text = title.textContent, heading = title.closest('h1');
    let c = 0;
    heading.setAttribute('aria-label', text);
    title.replaceChildren(...text.split(/(\s+)/).map(part => {
      if (!part.trim()) return document.createTextNode(part);
      const word = Object.assign(document.createElement('span'), { className: 'word' });
      word.append(...[...part].map(ch => {
        const s = Object.assign(document.createElement('span'), { className: 'char', textContent: ch });
        s.style.setProperty('--c', c++);
        return s;
      }));
      return word;
    }));
    const restore = () => { if (unfinished.delete(restore)) { title.textContent = text; heading.removeAttribute('aria-label'); } };
    unfinished.add(restore);
    setTimeout(restore, c * 45 + 1050);
  }

  // --- 3. 숫자 세기: "7명", "12개" 처럼 숫자로 시작하는 짧은 값만 (날짜 제외) ---
  const countUp = el => {
    const text = el.textContent, m = text.match(/^(\d{1,6})(\s?[^\d\s.:\-/]*)$/);
    if (!m || +m[1] < 2) return;
    let raf;
    const start = performance.now();
    const finish = () => { if (unfinished.delete(finish)) { cancelAnimationFrame(raf); el.textContent = text; } };
    const step = now => {
      const t = Math.min((now - start) / 1300, 1);
      if (t === 1) return finish();
      el.textContent = Math.round(m[1] * (1 - (1 - t) ** 4)) + m[2];
      raf = requestAnimationFrame(step);
    };
    unfinished.add(finish);
    raf = requestAnimationFrame(step);
  };
  if (on() && !document.body.classList.contains('editing')) watch($$('[data-count]'), countUp);

  // '바로 수정'을 누르면 중간 값이 저장되지 않도록 먼저 원래 글자로 되돌림
  document.addEventListener('click', e => {
    if (e.target.closest('[data-edit-toggle]')) [...unfinished].forEach(f => f());
  }, true);

  // --- 4. 스크롤에 따라 변하는 것: 첫 화면, 타일, 읽기 막대 ---
  const heroIn = document.querySelector('.hero-in');
  const tilesNow = () => $$('.tiles .tile');
  let tiles = tilesNow();
  const article = document.querySelector('article.prose');
  if (article) document.body.append(Object.assign(document.createElement('div'), { className: 'progress' }));
  let ticking = false;
  const clamp = n => Math.max(0, Math.min(1, n));
  const onScroll = () => {
    ticking = false;
    const vh = innerHeight;
    if (heroIn) {
      const p = on() && !document.body.classList.contains('editing') ? clamp(scrollY / (vh * .8)) : 0;
      heroIn.style.transform = p ? `translateY(${p * 90}px) scale(${1 - p * .16})` : '';
      heroIn.style.opacity = p ? 1 - p * .9 : '';
    }
    // 크기를 바꾸기 전에 위치를 한꺼번에 읽어 끊김을 막음
    const tops = tiles.map(t => t.offsetTop - scrollY);
    tiles.forEach((t, i) => {
      const p = clamp((vh - tops[i]) / (vh * .55));
      t.style.setProperty('--grow', .88 + p * .12);
      t.style.setProperty('--corner', `${(1 - p) * 48}px`);
    });
    if (article) {
      const r = article.getBoundingClientRect();
      root.style.setProperty('--read', clamp((vh * .6 - r.top) / Math.max(r.height, 1)));
    }
  };
  const queue = () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } };
  addEventListener('scroll', queue, { passive: true });
  addEventListener('resize', queue);
  addEventListener('refreshed', () => { tiles = tilesNow(); onScroll(); });  // 목록을 새로 그린 뒤
  onScroll();

  // --- 5. 마우스 반응: 타일의 빛, 카드 기울기, 끌려오는 버튼 ---
  //      목록이 새로 그려져도 동작하도록 문서에 한 번만 연결
  const light = e => {
    const t = e.target.closest?.('.tiles .tile');
    if (!t) return null;
    const r = t.getBoundingClientRect();
    t.style.setProperty('--mx', `${e.clientX - r.left}px`);
    t.style.setProperty('--my', `${e.clientY - r.top}px`);
    return t;
  };
  document.addEventListener('pointerdown', e => {  // 터치: 누른 자리에서 호버 색이 잠깐 번짐
    if (e.pointerType === 'mouse') return;
    const t = light(e);
    if (t) { t.classList.add('lit'); setTimeout(() => t.classList.remove('lit'), 700); }
  });
  if (mouse) {
    const FOLLOW = [
      ['.card', (x, y) => `perspective(900px) rotateX(${-y * 9}deg) rotateY(${x * 9}deg) translateY(-6px)`],
      ['.hero .btn, .tiles .btn', (x, y) => `translate(${x * 16}px, ${y * 14}px) scale(1.05)`],
    ];
    const moving = new Set();
    const reset = el => { el.style.transform = ''; moving.delete(el); };
    document.addEventListener('pointermove', e => {
      light(e);
      [...moving].forEach(el => { if (!el.contains(e.target)) reset(el); });
      if (!on() || document.body.matches('.editing, .sorting')) return;
      FOLLOW.forEach(([selector, style]) => {
        const el = e.target.closest?.(selector);
        if (!el) return;
        const r = el.getBoundingClientRect();
        el.style.transform = style((e.clientX - r.left) / r.width - .5, (e.clientY - r.top) / r.height - .5);
        moving.add(el);
      });
    });
    document.addEventListener('pointerdown', () => [...moving].forEach(reset));
    document.documentElement.addEventListener('pointerleave', () => [...moving].forEach(reset));
  }

  // --- 6. 메뉴: 미끄러지는 밑줄, 모바일 메뉴 순서 ---
  const links = document.querySelector('.nav-links');
  $$('a', links).forEach((a, i) => a.style.setProperty('--n', i));
  const glider = links.appendChild(Object.assign(document.createElement('i'), { className: 'nav-glider' }));
  const glide = a => {
    if (!a) { glider.style.opacity = 0; return; }
    glider.style.transform = `translateX(${a.offsetLeft}px) scaleX(${a.offsetWidth})`;
    glider.style.opacity = 1;
  };
  const current = links.querySelector(':scope > a[aria-current]') || links.querySelector(':scope > details:has([aria-current])');
  $$(':scope > a, :scope > details', links).forEach(a => {
    a.addEventListener('pointerenter', () => glide(a));
    a.addEventListener('focus', () => glide(a));
  });
  links.addEventListener('pointerleave', () => glide(current));
  links.addEventListener('focusout', () => glide(current));
  glide(current);
  addEventListener('resize', () => glide(current));

  // --- 7. 글 목록에서 누른 제목이 상세 화면의 제목으로 이어짐 ---
  document.addEventListener('click', e => {
    const a = e.target.closest('.row-item h2 a, .entry h3 a, .timeline h2 a');
    if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) a.style.viewTransitionName = 'post-title';
  });
  addEventListener('pageshow', e => { if (e.persisted) $$('.row-item h2 a, .entry h3 a, .timeline h2 a').forEach(a => { a.style.viewTransitionName = ''; }); });

  // --- 8. 하트 터뜨리기 (좋아요) ---
  const burst = el => {
    if (!on()) return;
    el.classList.remove('beat'); void el.offsetWidth; el.classList.add('beat');
    const r = el.getBoundingClientRect();
    for (let i = 0; i < 14; i++) {
      const s = Object.assign(document.createElement('span'), { className: 'spark', textContent: '❤️', ariaHidden: 'true' });
      s.style.left = `${r.left + r.width * .3}px`; s.style.top = `${r.top}px`;
      document.body.append(s);
      const x = (Math.random() - .5) * 190, y = -70 - Math.random() * 130, size = .5 + Math.random() * .9;
      s.animate([
        { transform: 'scale(0)', opacity: 1 },
        { transform: `translate(${x * .8}px, ${y}px) scale(${size})`, opacity: 1, offset: .55 },
        { transform: `translate(${x}px, ${y + 50}px) scale(${size * .6}) rotate(${x}deg)`, opacity: 0 },
      ], { duration: 900 + Math.random() * 500, easing: 'cubic-bezier(.16,1,.3,1)' }).onfinish = () => s.remove();
    }
  };

  // --- 9. 켜기/끄기 버튼. 선택은 이 브라우저에 기억 ---
  const toggle = document.querySelector('.motion-toggle');
  const label = () => { toggle.textContent = on() ? '움직임 끄기' : '움직임 켜기'; };
  toggle.addEventListener('click', () => {
    root.classList.toggle('motion');
    try { localStorage.setItem('motion', on() ? 'on' : 'off'); } catch { /* 저장 불가 */ }
    [...unfinished].forEach(f => f());
    label(); onScroll();
    dispatchEvent(new Event('motionchange'));
  });
  toggle.hidden = false;
  label();

  window.motion = { on, burst };
})();
