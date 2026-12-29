/* 관리 화면: 표의 칸을 고치면 그 칸만 바로 저장 */
(() => {
  const { toast, post } = window.site;
  document.querySelectorAll('.grid tr[data-field-url]').forEach(row => {
    row.querySelectorAll('[name]').forEach(input => {
      const isCheck = input.type === 'checkbox';
      const read = () => isCheck ? input.checked : input.value;
      let before = read();
      input.addEventListener('change', async () => {
        const value = read();
        try {
          await post(row.dataset.fieldUrl, { field: input.name, value: isCheck ? (value ? 'on' : '') : value });
          before = value;
          input.classList.remove('bad');
          input.classList.add('ok');
          setTimeout(() => input.classList.remove('ok'), 900);
          toast('저장했습니다.');
        } catch (err) {
          // 글자는 남겨 두어 고쳐서 다시 저장할 수 있게 하고, 체크만 되돌림
          if (isCheck) input.checked = before; else input.classList.add('bad');
          toast(err.message, true);
        }
      });
      // 한 줄 입력은 Enter 로 저장
      if (input.tagName === 'INPUT') input.addEventListener('keydown', e => { if (e.key === 'Enter') input.blur(); });
    });
  });
  // 모바일 가로 메뉴에서 현재 항목이 보이도록 이동
  const side = document.querySelector('.side');
  const current = side?.querySelector('[aria-current]');
  if (current && side.scrollWidth > side.clientWidth) side.scrollLeft = current.offsetLeft - 40;
})();

/* 체크박스로 골라 한꺼번에 바꾸기·지우기 */
(() => {
  const { toast, post } = window.site;
  const bar = document.querySelector('.bulkbar');
  if (!bar) return;
  const all = document.querySelector('[data-pick-all]');
  const boxes = () => [...document.querySelectorAll('[data-pick]')];
  const picked = () => boxes().filter(b => b.checked);
  const sync = () => {
    const n = picked().length;
    bar.hidden = !n;
    bar.querySelector('b').textContent = `${n}개 선택`;
    boxes().forEach(b => b.closest('tr').classList.toggle('picked', b.checked));
    document.querySelectorAll('[data-pick-all]').forEach(a => { a.checked = n === boxes().length; a.indeterminate = n > 0 && !a.checked; });
  };
  // Shift 를 누르고 체크하면 사이의 항목을 모두 선택
  let last = null;
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-pick]');
    if (!b) return;
    if (e.shiftKey && last) {
      const list = boxes(), [i, j] = [list.indexOf(last), list.indexOf(b)].sort((x, y) => x - y);
      list.slice(i, j + 1).forEach(x => { x.checked = b.checked; });
    }
    last = b;
    sync();
  });
  document.querySelectorAll('[data-pick-all]').forEach(a => a.addEventListener('change', () => { boxes().forEach(b => { b.checked = a.checked; }); sync(); }));
  bar.querySelector('[data-clear]').addEventListener('click', () => { boxes().forEach(b => { b.checked = false; }); sync(); });

  const run = async fields => {
    const data = new FormData();
    picked().forEach(b => data.append('ids', b.value));
    Object.entries(fields).forEach(([k, v]) => data.append(k, v));
    try {
      await post(bar.dataset.url, data);
      location.reload();
    } catch (err) { toast(err.message, true); }
  };
  // 무엇을 바꿀지 고르면 그에 맞는 값 목록만 보여 줌
  const what = bar.querySelector('[data-what]');
  const values = [...bar.querySelectorAll('[data-values]')];
  const show = () => values.forEach(v => { v.hidden = v.dataset.values !== what.value; });
  what?.addEventListener('change', show);
  if (what) show();
  bar.querySelector('[data-apply]')?.addEventListener('click', () => {
    const value = values.find(v => !v.hidden).value;
    run(what.value === 'move' ? { action: 'move', value } : { action: 'set', field: what.value, value });
  });
  bar.querySelector('[data-delete]')?.addEventListener('click', () => {
    if (confirm(`${picked().length}개를 삭제할까요? ${bar.dataset.warning || ''}`)) run({ action: 'delete' });
  });
  sync();
})();

/* 상단 메뉴 편집 */
(() => {
  const { toast, post, pickPage } = window.site;
  const tree = document.querySelector('.menu-tree');
  if (!tree) return;
  const ids = list => [...list.children].filter(el => el.dataset.id);
  const save = async () => {
    const data = ids(tree).map(el => {
      const kids = el.querySelector('.menu-kids');
      return { id: el.dataset.id, children: kids ? ids(kids).map(k => k.dataset.id) : [] };
    });
    try { await post('/manage/menu/save/', { tree: JSON.stringify(data) }); toast('메뉴를 저장했습니다.'); } catch (err) { toast(err.message, true); }
    syncPlaces();
  };
  document.addEventListener('sorted', save);
  // 끌기 대신 목록에서 골라 폴더로 옮길 수도 있음
  const syncPlaces = () => tree.querySelectorAll('[data-place]').forEach(s => {
    const folder = s.closest('[data-id]').parentElement.closest('[data-id]');
    s.value = folder ? folder.dataset.id : '';
  });
  tree.addEventListener('change', async e => {
    const row = e.target.closest('[data-id]'), url = `/manage/menu/${row.dataset.id}/`;
    if (e.target.matches('[data-place]')) {
      const folder = e.target.value ? tree.querySelector(`[data-id="${e.target.value}"] .menu-kids`) : tree;
      folder.append(row);
      save();
      return;
    }
    try {
      const json = await post(url, e.target.type === 'checkbox' ? { action: 'visible', value: e.target.checked ? 'on' : '' } : { action: 'label', value: e.target.value });
      if (e.target.type === 'text') e.target.value = json.label;
      toast('저장했습니다.');
    } catch (err) { toast(err.message, true); }
  });
  tree.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.type === 'text') e.target.blur(); });
  tree.addEventListener('click', async e => {
    const btn = e.target.closest('[data-remove-item]');
    if (!btn || !confirm(btn.dataset.removeItem)) return;
    try { await post(`/manage/menu/${btn.closest('[data-id]').dataset.id}/`, { action: 'delete' }); location.reload(); } catch (err) { toast(err.message, true); }
  });
  const add = async fields => { try { await post('/manage/menu/add/', fields); location.reload(); } catch (err) { toast(err.message, true); } };
  document.querySelector('[data-add-folder]').addEventListener('click', async () => {
    const label = await window.site.ask('폴더 만들기', '메뉴에 보일 이름', '', '만들기');
    if (label) add({ kind: 'folder', label });
  });
  document.querySelector('[data-add-page]').addEventListener('click', async () => {
    try { const page = await pickPage(); if (page) add({ kind: 'url', label: page.title.slice(0, 50), url: page.url }); } catch (err) { toast(err.message, true); }
  });
  document.querySelector('[data-add-url]').addEventListener('click', async () => {
    const url = await window.site.ask('외부 링크 추가', '연결할 주소', 'https://', '다음');
    if (!url || url === 'https://') return;
    const label = await window.site.ask('외부 링크 추가', '메뉴에 보일 이름', '', '추가');
    if (label) add({ kind: 'url', label, url });
  });
  syncPlaces();
})();
