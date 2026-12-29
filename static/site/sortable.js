/* 끌어서 순서 바꾸기. 마우스·터치·키보드(손잡이에서 방향키) 모두 지원
   <목록 data-sort="저장 주소"> 안의 <항목 data-id="번호"> 를 <버튼 data-handle> 로 끔
   data-group 이 같은 목록끼리는 항목을 서로 옮길 수 있음 (메뉴 폴더) */
(() => {
  const { post, toast } = window.site;
  const itemsOf = list => [...list.children].filter(el => el.dataset.id);

  // 다른 항목이 밀려나는 모습을 부드럽게 보여 줌
  const slide = (lists, change) => {
    const all = lists.flatMap(itemsOf), before = new Map(all.map(el => [el, el.getBoundingClientRect()]));
    change();
    if (!window.motion?.on()) return;
    all.forEach(el => {
      if (el.classList.contains('dragging')) return;
      const a = before.get(el), b = el.getBoundingClientRect(), dx = a.left - b.left, dy = a.top - b.top;
      if (dx || dy) el.animate([{ translate: `${dx}px ${dy}px` }, { translate: '0 0' }], { duration: 260, easing: 'cubic-bezier(.16,1,.3,1)' });
    });
  };

  const save = async list => {
    list.dispatchEvent(new CustomEvent('sorted', { bubbles: true }));
    if (!list.dataset.sort) return;
    const data = new FormData();
    itemsOf(list).forEach(el => data.append('ids', el.dataset.id));
    try {
      await post(list.dataset.sort, data);
      toast('순서를 저장했습니다.');
    } catch (err) { toast(err.message, true); }
  };

  document.addEventListener('pointerdown', e => {
    const handle = e.target.closest('[data-handle]');
    if (!handle || e.button) return;
    const item = handle.closest('[data-id]');
    let list = item.parentElement;
    const first = list, order = itemsOf(list).indexOf(item);
    const lists = first.dataset.group ? [...document.querySelectorAll(`[data-group="${first.dataset.group}"]`)] : [first];
    const start = item.getBoundingClientRect(), grab = { x: e.clientX - start.left, y: e.clientY - start.top };
    let { clientX: x, clientY: y } = e, frame = 0, moved = false;
    e.preventDefault();
    document.documentElement.setPointerCapture(e.pointerId);
    item.classList.add('dragging');
    document.body.classList.add('sorting');

    const place = () => {  // 원래 자리와 포인터의 차이만큼 띄워서 보여 줌
      item.style.translate = '';
      const r = item.getBoundingClientRect();
      item.style.translate = `${x - grab.x - r.left}px ${y - grab.y - r.top}px`;
    };
    const seek = () => {
      item.style.translate = '';
      const mine = item.getBoundingClientRect();
      // 포인터가 들어 있는 가장 안쪽 목록 (폴더 안에는 폴더를 넣을 수 없음)
      const inside = lists.filter(l => {
        const r = l.getBoundingClientRect();
        return !item.contains(l) && !(l.dataset.nested && item.dataset.kind === 'folder') && x > r.left && x < r.right && y > r.top && y < r.bottom;
      }).pop();
      if (inside && inside !== list) {
        slide(lists, () => {
          const next = itemsOf(inside).find(el => { const r = el.getBoundingClientRect(); return y < r.top + r.height / 2; });
          next ? next.before(item) : inside.append(item);
        });
        list = inside; moved = true;
        return;
      }
      const siblings = itemsOf(list);
      const target = siblings.find(el => {
        if (el === item) return false;
        const r = el.getBoundingClientRect();
        return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
      });
      if (!target) return;
      const r = target.getBoundingClientRect();
      const sameRow = Math.min(r.bottom, mine.bottom) - Math.max(r.top, mine.top) > Math.min(r.height, mine.height) / 2;
      const after = siblings.indexOf(target) > siblings.indexOf(item);
      const past = sameRow ? (after ? x > r.left + r.width * .4 : x < r.left + r.width * .6)
        : (after ? y > r.top + Math.min(r.height / 2, 60) : y < r.bottom - Math.min(r.height / 2, 60));
      if (past) { slide([list], () => after ? target.after(item) : target.before(item)); moved = true; }
    };
    const tick = () => {
      const edge = 90, speed = y < edge ? y - edge : y > innerHeight - edge ? y - innerHeight + edge : 0;
      if (speed) scrollBy(0, speed / 5);  // 화면 끝에서는 자동으로 스크롤
      seek(); place();
      frame = requestAnimationFrame(tick);
    };
    const move = ev => { x = ev.clientX; y = ev.clientY; };
    const finish = cancel => {
      cancelAnimationFrame(frame);
      ['pointermove', 'pointerup', 'pointercancel', 'keydown'].forEach((n, i) => document.removeEventListener(n, [move, up, abort, key][i]));
      item.style.translate = '';
      item.classList.remove('dragging');
      document.body.classList.remove('sorting');
      if (cancel) { const rest = itemsOf(first).filter(el => el !== item); rest[order] ? rest[order].before(item) : first.append(item); }
      else if (moved && (list !== first || itemsOf(list).indexOf(item) !== order)) save(list);
    };
    const up = () => finish(false), abort = () => finish(true), key = ev => { if (ev.key === 'Escape') finish(true); };
    document.addEventListener('pointermove', move);
    document.addEventListener('pointerup', up);
    document.addEventListener('pointercancel', abort);
    document.addEventListener('keydown', key);
    frame = requestAnimationFrame(tick);
  });

  // 키보드: 손잡이에서 방향키로 한 칸씩
  let timer;
  document.addEventListener('keydown', e => {
    const handle = e.target.closest?.('[data-handle]');
    const step = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 }[e.key];
    if (!handle || !step) return;
    e.preventDefault();
    const item = handle.closest('[data-id]'), list = item.parentElement, all = itemsOf(list);
    const target = all[all.indexOf(item) + step];
    if (!target) return;
    slide([list], () => step > 0 ? target.after(item) : target.before(item));
    handle.focus();
    clearTimeout(timer);
    timer = setTimeout(() => save(list), 500);  // 연달아 누르면 마지막에 한 번만 저장
  });
})();
