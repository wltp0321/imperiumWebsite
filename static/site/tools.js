/* 관리자 입력 도구: 컬러 팔레트(data-color), 홈페이지에서 링크 고르기(data-link), 막대(data-range) */
(() => {
  const { toast, palette } = window.site;
  const make = (tag, cls = '', text = '') => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const button = (text, cls, onClick) => {
    const el = make('button', cls, text);
    el.type = 'button';
    el.addEventListener('click', onClick);
    return el;
  };
  const changed = input => input.dispatchEvent(new Event('input', { bubbles: true }));

  // --- 색상 칸 ---
  const colorField = input => {
    const optional = !input.required;
    const chip = make('span', 'chip');
    const panel = make('div', 'color-panel');
    const native = Object.assign(make('input'), { type: 'color' });
    native.setAttribute('aria-label', '원하는 색 직접 고르기');
    const set = value => { input.value = value; show(); changed(input); };
    const show = () => {
      const ok = /^#[0-9a-f]{6}$/i.test(input.value);
      chip.style.background = ok ? input.value : '';
      chip.classList.toggle('none', !ok);
      if (ok) native.value = input.value;
      panel.querySelectorAll('.swatches button').forEach(b => b.classList.toggle('on', b.title === input.value.toLowerCase()));
    };
    const toggle = button('팔레트', 'btn btn-soft', () => {
      panel.hidden = !panel.hidden;
      toggle.setAttribute('aria-expanded', !panel.hidden);
    });
    toggle.setAttribute('aria-expanded', 'false');
    const custom = make('label', 'custom', '직접 고르기 ');
    custom.append(native);
    panel.append(palette(set), custom);
    if (optional) panel.append(button('색 없음', 'text-btn', () => set('')));
    panel.hidden = true;
    const row = make('div', 'color-row');
    input.before(row);
    row.append(chip, input, toggle);
    row.after(panel);
    chip.addEventListener('click', () => toggle.click());
    native.addEventListener('input', () => set(native.value));
    input.addEventListener('input', show);
    show();
  };

  // --- 홈페이지 지도: 트리에서 고르면 Promise 로 {title, url} 을 돌려줌 ---
  const pickPage = async () => {
    const res = await fetch('/manage/sitemap/', { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
    const json = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(json.error || '홈페이지 목록을 불러오지 못했습니다.');
    return new Promise(resolve => {
      const box = make('dialog', 'quick site-map');
      const search = Object.assign(make('input', 'input'), { type: 'search', placeholder: '제목으로 찾기' });
      search.setAttribute('aria-label', '페이지 찾기');
      let result = null;
      const branch = node => {
        const li = make('li');
        const pick = button(node.title, 'node', () => { result = node; box.close(); });
        pick.append(make('small', '', decodeURI(node.url)));
        if (node.children.length) {
          const d = make('details'), s = make('summary');
          s.setAttribute('aria-label', `${node.title} 아래 ${node.children.length}개 펼치기`);
          s.append(make('span', 'count', `${node.children.length}`));
          const ul = make('ul');
          ul.append(...node.children.map(branch));
          d.append(s, ul);
          li.append(pick, d);
        } else li.append(pick);
        return li;
      };
      const tree = make('ul', 'tree');
      tree.append(...json.tree.map(branch));
      search.addEventListener('input', () => {
        const q = search.value.trim().toLowerCase();
        tree.querySelectorAll('li').forEach(li => { li.hidden = !!q && !li.textContent.toLowerCase().includes(q); });
        tree.querySelectorAll('details').forEach(d => { d.open = !!q; });
      });
      box.append(make('h2', '', '홈페이지에서 고르기'), search, tree, button('취소', 'btn btn-soft', () => box.close()));
      box.addEventListener('close', () => { box.remove(); resolve(result); });
      document.body.append(box);
      box.showModal();
    });
  };
  const linkField = input => {
    const row = make('div', 'link-row');
    const open = button('홈페이지에서 고르기', 'btn btn-soft', async () => {
      try {
        const page = await pickPage();
        if (page) { input.value = page.url; changed(input); }
      } catch (err) { toast(err.message, true); }
    });
    input.before(row);
    row.append(input, open);
    row.after(make('p', 'help', '외부 사이트는 https:// 로 시작하는 주소를 적으세요.'));
  };

  const rangeField = input => {
    const out = make('output', 'range-out', input.value);
    input.after(out);
    input.addEventListener('input', () => { out.textContent = input.value; });
  };

  // --- 메인 박스 미리보기: 입력하는 대로 바뀜 ---
  const tilePreview = form => {
    const name = n => form.querySelector(`[name=${n}]`);
    if (!name('hover_color')) return;
    const box = make('div', 'tile tile-preview');
    const title = make('h2'), text = make('p'), btn = make('span', 'btn');
    box.append(title, text, btn);
    form.prepend(box);
    const lum = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
      .reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0);
    const valid = c => /^#[0-9a-f]{6}$/i.test(c);
    const draw = () => {
      const a = valid(name('color').value) ? name('color').value : '#f5f5f7';
      const b = valid(name('color2').value) ? name('color2').value : '';
      const light = 1.05 / ((b ? (lum(a) + lum(b)) / 2 : lum(a)) + .05) >= 3.2;
      const [la, lb] = [lum(a), lum('#0071e3')];
      box.classList.toggle('tile-light', light);
      box.classList.toggle('tile-blue', !b && (Math.max(la, lb) + .05) / (Math.min(la, lb) + .05) >= 2.8);
      box.style.cssText = `--tile:${a};--tile2:${b || a};--hover:${name('hover_color').value || '#fff'};--glow:${name('glow').value}`;
      title.textContent = name('title').value || '제목';
      text.textContent = name('text').value;
      btn.textContent = name('button').value;
      btn.hidden = !btn.textContent;
    };
    form.addEventListener('input', draw);
    box.addEventListener('pointermove', e => {
      const r = box.getBoundingClientRect();
      box.style.setProperty('--mx', `${e.clientX - r.left}px`);
      box.style.setProperty('--my', `${e.clientY - r.top}px`);
    });
    draw();
  };

  /** 폼 안의 특수 입력칸을 모두 바꿔 줌 */
  const enhance = root => {
    root.querySelectorAll('[data-color]').forEach(colorField);
    root.querySelectorAll('[data-link]').forEach(linkField);
    root.querySelectorAll('[data-range]').forEach(rangeField);
    root.querySelectorAll('form').forEach(tilePreview);
  };
  Object.assign(window.site, { enhance, pickPage });
  enhance(document);
})();
