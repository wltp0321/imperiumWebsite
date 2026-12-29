/* 관리자 전용: 화면 위에서 항목 추가·수정·삭제 (item_tools.html, item_add.html 과 짝) */
(() => {
  const { toast, post, syncEditing } = window.site;
  const EMOJI = [...'😀😎🤪🥳🤝👥🏆🎮🕹️⛏️🗡️🛡️🏰🌍🌱🔥⚡🚀⭐💎🎯🎨🎬🎵💬📅📌📣🔧⚙️💻🍗❤️'.matchAll(/\p{Extended_Pictographic}\uFE0F?/gu)].map(m => m[0]);

  // --- 바뀐 목록만 새로 받아 교체 (페이지 새로고침 없음) ---
  const refresh = async name => {
    const res = await fetch(location.href, { cache: 'no-store' });
    const fresh = new DOMParser().parseFromString(await res.text(), 'text/html').querySelector(`[data-list="${name}"]`);
    const list = document.querySelector(`[data-list="${name}"]`);
    if (!res.ok || !fresh) { location.reload(); return; }
    fresh.querySelectorAll('[data-anim], [data-stagger]').forEach(el => { el.removeAttribute('data-anim'); el.removeAttribute('data-stagger'); });
    list.replaceChildren(...fresh.childNodes);
    syncEditing();
    list.dispatchEvent(new CustomEvent('refreshed', { bubbles: true }));
    return list;
  };

  // --- 추가·수정 창 ---
  const dialog = document.createElement('dialog');
  dialog.className = 'quick';
  document.body.append(dialog);
  let current = '';

  const show = html => {
    dialog.innerHTML = html;
    dialog.setAttribute('aria-label', dialog.querySelector('h2').textContent);
    const emoji = dialog.querySelector('[name=emoji]');
    if (emoji) {
      const palette = document.createElement('div');
      palette.className = 'palette';
      EMOJI.forEach(char => {
        const b = Object.assign(document.createElement('button'), { type: 'button', textContent: char });
        b.setAttribute('aria-label', `이모지 ${char} 선택`);
        b.addEventListener('click', () => { emoji.value = char; });
        palette.append(b);
      });
      emoji.after(palette);
    }
    window.site.enhance(dialog);
    dialog.classList.toggle('wide', !!dialog.querySelector('.tile-preview'));
    if (!dialog.open) dialog.showModal();
    (dialog.querySelector('.field:has(.errors) :is(input, textarea)') || dialog.querySelector('[name=title]'))?.focus();
  };

  const open = async (url, list) => {
    current = list;
    const res = await fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
    const json = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(json.error || '창을 열지 못했습니다. 새로고침한 뒤 다시 시도해 주세요.');
    show(json.html);
  };

  dialog.addEventListener('click', e => { if (e.target.closest('[data-close]')) dialog.close(); });
  dialog.addEventListener('submit', async e => {
    e.preventDefault();
    const button = dialog.querySelector('[type=submit]');
    if (button.disabled) return;
    button.disabled = true;  // 두 번 눌러 중복 추가되는 것을 방지
    try {
      const json = await post(e.target.getAttribute('action'), new FormData(e.target));
      if (!json.ok) { show(json.html); return; }  // 입력 오류 표시
      dialog.close();
      await refresh(current);
      toast('저장했습니다.');
    } catch (err) {
      button.disabled = false;  // 입력한 내용은 그대로 남김
      toast(err.message, true);
    }
  });

  // --- 버튼 ---
  document.addEventListener('click', async e => {
    const btn = e.target.closest('[data-quick], [data-remove]');
    if (!btn || btn.disabled) return;
    const list = btn.dataset.target || btn.closest('[data-list]').dataset.list;
    const { quick, remove, name } = btn.dataset;
    btn.disabled = true;
    try {
      if (quick) await open(quick, list);
      if (remove && confirm(`'${name}' 항목을 삭제할까요? 수정 기록에서 되살릴 수 있습니다.`)) {
        await post(remove, {});
        await refresh(list);
        toast('삭제했습니다.');
      }
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });
})();
