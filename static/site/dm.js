/* 메시지: 상대 찾기, 보내기, 새 메시지 자동 확인 */
(() => {
  const { post, toast } = window.site;
  // --- 상대 찾기 ---
  const search = document.getElementById('dm-search'), found = document.querySelector('.dm-found');
  let timer;
  search?.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const q = search.value.trim();
      if (!q) { found.replaceChildren(); return; }
      const { people } = await (await fetch(`/messages/people/?q=${encodeURIComponent(q)}`)).json();
      if (q !== search.value.trim()) return;
      found.replaceChildren(...(people.length ? people.map(p => {
        const li = document.createElement('li'), b = document.createElement('button');
        const face = Object.assign(document.createElement('span'), { className: 'avatar', textContent: p.name.slice(0, 1) });
        const name = Object.assign(document.createElement('b'), { textContent: p.name });
        const sub = Object.assign(document.createElement('small'), { textContent: p.status || `@${p.username}` });
        b.append(face, name, document.createElement('i'), sub);
        b.addEventListener('click', () => { location.href = `/messages/${p.id}/`; });
        li.append(b);
        return li;
      }) : [Object.assign(document.createElement('li'), { className: 'muted', textContent: '찾는 회원이 없습니다.', style: 'padding:12px 18px' })]));
    }, 250);
  });

  // --- 대화창 ---
  const room = document.querySelector('.dm-room[data-id]');
  if (!room) return;
  const log = room.querySelector('.dm-log'), form = room.querySelector('.dm-send'), box = form?.querySelector('textarea');
  const base = `/messages/${room.dataset.id}/`;
  let last = Number(room.dataset.last), busy = false;
  const atBottom = () => log.scrollHeight - log.scrollTop - log.clientHeight < 80;
  const down = () => { log.scrollTop = log.scrollHeight; };
  const add = html => {
    const t = document.createElement('template');
    t.innerHTML = html;
    t.content.querySelectorAll('.bubble').forEach(b => {
      if (Number(b.dataset.id) <= last) { b.nextElementSibling?.remove(); b.remove(); } else b.classList.add('new');
    });
    log.append(t.content);
  };
  const markRead = id => log.querySelectorAll('.bubble-time.me[data-id]').forEach(el => {
    if (Number(el.dataset.id) <= id) { el.querySelector('.read').textContent = ' 읽음'; el.removeAttribute('data-id'); }
  });
  down();

  const send = async () => {
    const body = box.value.trim();
    if (!body || busy) return;
    busy = true;
    try {
      const json = await post(`${base}send/`, { body });
      box.value = '';
      add(json.html);
      last = Math.max(last, json.last);
      down();
    } catch (err) { toast(err.message, true); }
    busy = false;
    box.focus();
  };
  form?.addEventListener('submit', e => { e.preventDefault(); send(); });
  box?.addEventListener('keydown', e => {
    // PC는 Enter 로 보내고 Shift+Enter 로 줄바꿈. 한글 조합 중에는 무시
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && matchMedia('(hover: hover)').matches) { e.preventDefault(); send(); }
  });

  const poll = async () => {
    if (!document.hidden && !busy) {
      try {
        const res = await fetch(`${base}poll/?after=${last}`, { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
        if (res.ok) {
          const json = await res.json(), stick = atBottom();
          if (json.last > last) { add(json.html); last = json.last; if (stick) down(); }
          markRead(json.read);
        } else if (res.status === 401) { toast('로그인이 만료되었습니다. 다시 로그인해 주세요.', true); return; }
      } catch { /* 연결이 끊기면 다음에 다시 확인 */ }
    }
    setTimeout(poll, 4000);
  };
  setTimeout(poll, 4000);

  const more = room.querySelector('[data-more]');
  more?.addEventListener('click', async () => {
    const first = log.querySelector('.bubble')?.dataset.id;
    const json = await (await fetch(`${base}?before=${first}`)).json();
    const height = log.scrollHeight;
    more.insertAdjacentHTML('afterend', json.html);
    log.scrollTop += log.scrollHeight - height;
    if (!json.more) more.remove();
  });
  room.querySelectorAll('form[data-confirm]').forEach(f => f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));
})();
