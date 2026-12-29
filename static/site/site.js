/* 모든 페이지 공통: 모바일 메뉴, 알림, 서버 통신, 관리자 바로 수정 */
(() => {
  const body = document.body;

  // --- 알림 ---
  const box = document.querySelector('.toasts');
  const dismiss = el => { el.classList.add('out'); setTimeout(() => el.remove(), 250); };
  const toast = (text, error = false) => {
    const el = document.createElement('div');
    el.className = 'toast' + (error ? ' error' : '');
    el.textContent = text;
    box.append(el);
    setTimeout(() => dismiss(el), error ? 6000 : 2500);
  };
  box.querySelectorAll('.toast').forEach(el => setTimeout(() => dismiss(el), 5000));

  // --- 서버로 POST. 실패하면 이유를 담은 Error 를 던짐 ---
  const post = async (url, data) => {
    const form = data instanceof FormData ? data : new FormData();
    if (form !== data) Object.entries(data).forEach(([k, v]) => form.append(k, v));
    let res, json = {};
    try {
      res = await fetch(url, {
        method: 'POST', body: form,
        headers: { 'X-CSRFToken': body.dataset.csrf || '', 'X-Requested-With': 'XMLHttpRequest' },
      });
      json = await res.json();
    } catch {
      if (!res) throw new Error('서버에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.');
    }
    if (!res.ok) throw new Error(json.error || '저장하지 못했습니다. 새로고침한 뒤 다시 시도해 주세요.');
    return json;
  };
  // --- 색상 팔레트: 회색 한 줄 + 색상 9줄, 밝기 6단계 ---
  const hex = (h, s, l) => {
    const f = n => {
      const k = (n + h / 30) % 12, a = s * Math.min(l, 1 - l);
      return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0');
    };
    return `#${f(0)}${f(8)}${f(4)}`;
  };
  const colors = [.95, .82, .66, .5, .36, .2].flatMap((l, row) => [
    ['#ffffff', '#f5f5f7', '#d2d2d7', '#86868b', '#1d1d1f', '#000000'][row],
    ...[2, 28, 46, 95, 150, 187, 211, 255, 325].map(h => hex(h, row > 3 ? .85 : .9, l)),
  ]);
  /** 팔레트 버튼들을 만들어 돌려줌. 고르면 pick(색) 호출 */
  const palette = pick => {
    const el = document.createElement('div');
    el.className = 'swatches';
    colors.forEach(c => {
      const b = Object.assign(document.createElement('button'), { type: 'button', title: c });
      b.style.background = c;
      b.setAttribute('aria-label', `색상 ${c}`);
      b.addEventListener('click', () => pick(c));
      el.append(b);
    });
    return el;
  };

  // --- 한 줄 입력 창 (브라우저 기본 prompt 대신) ---
  const ask = (title, label, value = '', button = '확인') => new Promise(resolve => {
    const box = Object.assign(document.createElement('dialog'), { className: 'quick' });
    box.innerHTML = '<h2></h2><form method="dialog" class="form"><div class="field"><label for="ask"></label><input id="ask" autocomplete="off"></div><div class="actions"><button class="btn"></button><button class="btn btn-soft" type="button">취소</button></div></form>';
    const input = box.querySelector('input'), [ok, cancel] = box.querySelectorAll('button');
    box.querySelector('h2').textContent = title;
    box.querySelector('label').textContent = label;
    ok.textContent = button; input.value = value;
    let result = null;
    box.querySelector('form').addEventListener('submit', () => { result = input.value.trim(); });
    cancel.addEventListener('click', () => box.close());
    box.addEventListener('close', () => { box.remove(); resolve(result); });
    document.body.append(box);
    box.showModal(); input.select();
  });
  window.site = { toast, post, palette, ask };

  // --- 주소 복사, 읽지 않은 메시지 수 ---
  document.addEventListener('click', async e => {
    if (!e.target.closest('[data-copy]')) return;
    const url = location.href.split('#')[0];
    try { await navigator.clipboard.writeText(url); } catch {
      const t = Object.assign(document.createElement('textarea'), { value: url });
      body.append(t); t.select(); document.execCommand('copy'); t.remove();
    }
    toast('주소를 복사했습니다.');
  });
  const badge = document.querySelector('[data-unread]');
  if (badge) setInterval(async () => {
    if (document.hidden) return;
    try {
      const { unread } = await (await fetch('/messages/unread/')).json();
      badge.textContent = unread; badge.hidden = !unread;
      badge.setAttribute('aria-label', `읽지 않은 메시지 ${unread}개`);
    } catch { /* 다음에 다시 확인 */ }
  }, 60000);

  // --- 모바일 메뉴 ---
  const nav = document.querySelector('.nav');
  const toggle = document.querySelector('.nav-toggle');
  const setMenu = open => {
    nav.classList.toggle('open', open);
    document.documentElement.classList.toggle('menu-open', open);
    toggle.setAttribute('aria-expanded', open);
    toggle.setAttribute('aria-label', open ? '메뉴 닫기' : '메뉴 열기');
  };
  toggle?.addEventListener('click', () => setMenu(!nav.classList.contains('open')));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && nav?.classList.contains('open')) { setMenu(false); toggle.focus(); }
  });
  matchMedia('(min-width: 1001px)').addEventListener('change', e => e.matches && nav && setMenu(false));

  // --- 상단 메뉴: 자리가 모자라면 뒤쪽 칸을 '더보기' 폴더로 옮김 ---
  const links = document.querySelector('.nav-links');
  const wide = matchMedia('(min-width: 1001px)');
  const overflow = links?.querySelector('[data-overflow]');
  const fitMenu = () => {
    if (!overflow) return;
    const box = overflow.querySelector('div');
    [...box.children].forEach(el => overflow.before(el));  // 원래대로 되돌린 뒤 다시 계산
    overflow.hidden = true;
    if (!wide.matches) return;
    while (links.scrollWidth > links.clientWidth + 1) {
      overflow.hidden = false;
      const last = overflow.previousElementSibling;
      if (!last) break;
      box.prepend(last);
    }
  };
  fitMenu();
  addEventListener('resize', fitMenu);
  document.fonts?.ready.then(fitMenu);

  // --- 메뉴 폴더: PC에서는 마우스를 올리면, 터치·키보드에서는 누르면 펼쳐짐 ---
  document.querySelectorAll('.nav-links > .nav-more').forEach(folder => {
    folder.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse' && wide.matches) folder.open = true; });
    folder.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && wide.matches) folder.open = false; });
    folder.querySelector('summary').addEventListener('click', e => {
      if (wide.matches && e.detail && matchMedia('(hover: hover)').matches) e.preventDefault();  // 마우스로 연 것을 바로 닫지 않게
    });
    folder.addEventListener('keydown', e => { if (e.key === 'Escape' && folder.open) { folder.open = false; folder.querySelector('summary').focus(); } });
  });
  document.addEventListener('click', e => document.querySelectorAll('.nav-links > .nav-more[open]').forEach(f => {
    if (wide.matches && !f.contains(e.target)) f.open = false;
  }));

  // --- 저장이 끝난 글의 임시 저장본 정리 (writer.js 와 짝) ---
  if (body.dataset.csrf && !document.querySelector('[data-writer]')) {
    try {
      Object.keys(localStorage).filter(k => k.startsWith('draft:')).forEach(k => {
        if (JSON.parse(localStorage[k]).submitted) localStorage.removeItem(k);
      });
    } catch { /* 저장소를 못 쓰는 브라우저 */ }
  }

  // --- 관리자: 사이트 위에서 바로 수정 ---
  const editBtn = document.querySelector('[data-edit-toggle]');
  if (!editBtn) return;
  const targets = () => [...document.querySelectorAll('[data-edit]')];
  const editable = !!document.querySelector('[data-edit], .edit-only');
  editBtn.hidden = !editable;

  const save = async el => {
    const value = el.innerText.replace(/\u00a0/g, ' ').trim();
    const before = el.dataset.before;
    if (value === before) return;
    try {
      await post(el.dataset.edit, { field: el.dataset.field, value });
      // 같은 데이터가 화면 여러 곳에 있으면 함께 갱신
      targets().filter(t => t.dataset.edit === el.dataset.edit && t.dataset.field === el.dataset.field)
        .forEach(t => { t.textContent = value; t.dataset.before = value; });
      toast('저장했습니다.');
    } catch (err) {
      toast(err.message, true);
      el.textContent = before;
    }
  };

  // 수정 모드에 맞춰 글자를 편집 가능/불가능하게 바꿈 (목록을 새로 그린 뒤에도 호출)
  const syncEditing = () => targets().forEach(el => {
    if (!body.classList.contains('editing')) { el.blur(); el.removeAttribute('contenteditable'); return; }
    if (el.isContentEditable) return;
    el.dataset.before = el.innerText.trim();
    el.setAttribute('contenteditable', 'plaintext-only');
    if (el.contentEditable !== 'plaintext-only') el.contentEditable = 'true';
  });
  window.site.syncEditing = syncEditing;

  const setEditing = on => {
    body.classList.toggle('editing', on);
    editBtn.setAttribute('aria-pressed', on);
    editBtn.textContent = on ? '수정 끝내기' : '수정 모드';
    syncEditing();
  };
  editBtn.addEventListener('click', () => {
    const on = !body.classList.contains('editing');
    setEditing(on);
    // 끝내기를 누를 때까지 다른 화면으로 옮겨도 유지. 탭을 닫으면 꺼짐
    try { on ? sessionStorage.setItem('editing', '1') : sessionStorage.removeItem('editing'); } catch { /* 저장 불가 */ }
    if (on) toast('항목을 옮기거나 고칠 수 있습니다. 점선 안의 글자는 눌러서 바로 고칩니다.');
  });
  try { if (editable && sessionStorage.getItem('editing')) setEditing(true); } catch { /* 저장 불가 */ }
  document.addEventListener('focusout', e => {
    if (e.target.matches?.('[data-edit]') && e.target.dataset.before !== undefined) save(e.target);
  });
  document.addEventListener('keydown', e => {
    const el = e.target;
    if (!el.matches?.('[data-edit]')) return;
    if (e.key === 'Escape') { el.textContent = el.dataset.before; el.blur(); }
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); el.blur(); }
  });
  // 수정 중에는 글자를 감싼 링크가 이동하지 않게 함
  document.addEventListener('click', e => {
    if (body.classList.contains('editing') && e.target.closest('[data-edit]')) e.preventDefault();
  }, true);
})();
