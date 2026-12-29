/* 글쓰기 편집기 (블로그·공지·작업 로그·새 페이지 공용)
   textarea[data-writer] 를 보이는 그대로 쓰는 편집기로 바꿈. 외부 라이브러리 없음
   1 화면 만들기  2 선택 영역  3 서식  4 사진·동영상  5 표·인용·코드  6 붙여넣기  7 저장·임시 저장 */
(() => {
  const { toast, post, palette, ask } = window.site;
  const uploadUrl = document.body.dataset.uploadUrl;
  const make = (tag, cls = '', text = '') => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const ICONS = {
    left: 'M3 5h18M3 10h11M3 15h18M3 20h11', center: 'M3 5h18M6 10h12M3 15h18M6 20h12', right: 'M3 5h18M10 10h11M3 15h18M10 20h11',
    list: 'M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01', undo: 'M8 5 4 9l4 4M4 9h10a6 6 0 0 1 0 12h-3', redo: 'm16 5 4 4-4 4M20 9H10a6 6 0 0 0 0 12h3',
  };
  const icon = name => `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;

  document.querySelectorAll('textarea[data-writer]').forEach(setup);

  function setup(area) {
    const form = area.form;
    const titleInput = form.querySelector('[name=title]');
    const cover = form.querySelector('[data-cover]');

    // --- 1. 화면 ---
    const root = make('div', 'writer');
    const bar = make('div', 'w-bar');
    const insertRow = make('div', 'w-row'), formatRow = make('div', 'w-row');
    const page = make('div', 'prose se w-page');
    const status = make('p', 'w-status');
    status.setAttribute('role', 'status');
    page.contentEditable = 'true';
    page.dataset.placeholder = '내용을 입력하세요';
    page.setAttribute('role', 'textbox');
    page.setAttribute('aria-multiline', 'true');
    page.setAttribute('aria-label', '본문');
    bar.setAttribute('role', 'toolbar');
    bar.setAttribute('aria-label', '글 도구');
    bar.append(insertRow, formatRow);
    area.before(root);
    root.append(bar, page, status);
    area.hidden = true; area.required = false;
    document.querySelector(`label[for="${area.id}"]`)?.removeAttribute('for');
    page.innerHTML = area.value;
    document.execCommand('defaultParagraphSeparator', false, 'p');

    // --- 2. 선택 영역: 도구를 누르느라 초점이 옮겨가도 기억 ---
    let range = null;
    document.addEventListener('selectionchange', () => {
      const s = getSelection();
      if (s.rangeCount && page.contains(s.anchorNode)) { range = s.getRangeAt(0).cloneRange(); syncBar(); }
    });
    const restore = () => {
      if (page.contains(document.activeElement) || document.activeElement === page) return;
      page.focus();
      if (!range) { range = document.createRange(); range.selectNodeContents(page); range.collapse(false); }
      const s = getSelection();
      s.removeAllRanges(); s.addRange(range);
    };
    const exec = (name, value = null, css = false) => {
      restore();
      document.execCommand('styleWithCSS', false, css);
      document.execCommand(name, false, value);
      tidy(); syncBar();
    };
    const within = selector => {
      const s = getSelection();
      const node = s.rangeCount && page.contains(s.anchorNode) ? s.anchorNode : range?.startContainer;
      const el = node?.nodeType === 1 ? node : node?.parentElement;
      const found = el?.closest(selector);
      return found && page.contains(found) && found !== page ? found : null;
    };
    const caret = (el, end = false) => {
      const r = document.createRange();
      r.selectNodeContents(el); r.collapse(!end);
      page.focus();
      const s = getSelection();
      s.removeAllRanges(); s.addRange(r);
    };
    const block = () => { let el = within('p, h1, h2, h3, h4, li, pre, blockquote, table, figure, div'); while (el && el.parentElement !== page) el = el.parentElement; return el; };
    /** 커서가 있는 문단 다음에 새 덩어리를 넣고, 그 아래에 빈 문단을 둠 */
    const insertBlock = el => {
      restore();
      const here = block();
      const next = make('p'); next.innerHTML = '<br>';
      if (here) { here.after(el); if (here.tagName === 'P' && !here.textContent.trim() && !here.querySelector('img')) here.remove(); } else page.append(el);
      el.after(next);
      tidy(); changed();
      return next;
    };

    // --- 3. 서식 ---
    const tool = (row, label, html, onClick, name = '') => {
      const b = make('button');
      b.type = 'button'; b.title = label; b.innerHTML = html;
      b.setAttribute('aria-label', label);
      if (name) { b.dataset.name = name; b.setAttribute('aria-pressed', 'false'); }
      b.addEventListener('mousedown', e => e.preventDefault());  // 글자 선택이 풀리지 않게 함
      b.addEventListener('click', onClick);
      row.append(b);
      return b;
    };
    const select = (label, options, onPick) => {
      const el = make('select');
      el.setAttribute('aria-label', label);
      options.forEach(([v, t]) => el.append(new Option(t, v)));
      el.addEventListener('change', () => { onPick(el.value); page.focus(); });
      formatRow.append(el);
      return el;
    };
    const style = select('문단 모양', [['p', '본문'], ['h2', '큰 제목'], ['h3', '소제목']], v => exec('formatBlock', v));
    const size = select('글자 크기', [['', '크기'], ...[13, 15, 16, 18, 20, 24, 28, 34].map(n => [n, n])], v => {
      if (!v) return;
      restore();
      if (getSelection().isCollapsed) {  // 고른 글자가 없으면 이제부터 쓰는 글자에 적용
        const s = make('span', '', '\u200b');
        s.style.fontSize = `${v}px`;
        getSelection().getRangeAt(0).insertNode(s);
        caret(s, true); changed();
        return;
      }
      exec('fontSize', 7);  // 브라우저가 만든 <font size=7> 을 px 크기로 바꿈
      page.querySelectorAll('font[size="7"], span[style*="xxx-large"]').forEach(f => {
        f.querySelectorAll('[style*="font-size"]').forEach(c => { c.style.fontSize = ''; });
        const s = make('span');
        s.style.cssText = f.getAttribute('style') || '';
        s.style.fontSize = `${v}px`;
        s.append(...f.childNodes);
        f.replaceWith(s);
        const r = document.createRange(); r.selectNodeContents(s);
        getSelection().removeAllRanges(); getSelection().addRange(r);
      });
      changed();
    });
    tool(formatRow, '굵게 (Ctrl+B)', '<b>B</b>', () => exec('bold'), 'bold');
    tool(formatRow, '기울임 (Ctrl+I)', '<i>I</i>', () => exec('italic'), 'italic');
    tool(formatRow, '밑줄 (Ctrl+U)', '<u>U</u>', () => exec('underline'), 'underline');
    tool(formatRow, '취소선', '<s>S</s>', () => exec('strikeThrough'), 'strikeThrough');
    const colorTool = (label, html, command) => {
      const wrap = make('span', 'w-pop');
      const pop = make('div', 'w-colors');
      pop.hidden = true;
      const pick = c => { exec(command, c, true); pop.hidden = true; };
      pop.append(palette(pick));
      pop.addEventListener('mousedown', e => e.preventDefault());
      const row = { append: b => wrap.append(b) };
      tool(row, label, html, () => { root.querySelectorAll('.w-colors').forEach(p => { if (p !== pop) p.hidden = true; }); pop.hidden = !pop.hidden; });
      wrap.append(pop);
      formatRow.append(wrap);
    };
    colorTool('글자색', '<span class="w-a">가</span>', 'foreColor');
    colorTool('글자 배경색', '<span class="w-hl">가</span>', 'hiliteColor');
    document.addEventListener('click', e => { if (!e.target.closest('.w-pop')) root.querySelectorAll('.w-colors').forEach(p => { p.hidden = true; }); });
    tool(formatRow, '왼쪽 정렬', icon('left'), () => exec('justifyLeft', null, true), 'justifyLeft');
    tool(formatRow, '가운데 정렬', icon('center'), () => exec('justifyCenter', null, true), 'justifyCenter');
    tool(formatRow, '오른쪽 정렬', icon('right'), () => exec('justifyRight', null, true), 'justifyRight');
    tool(formatRow, '글머리 목록', icon('list'), () => exec('insertUnorderedList'), 'insertUnorderedList');
    tool(formatRow, '번호 목록', '1.', () => exec('insertOrderedList'), 'insertOrderedList');
    tool(formatRow, '서식 지우기', '<span>T<sub>x</sub></span>', () => { exec('removeFormat'); exec('formatBlock', 'p'); });
    tool(formatRow, '되돌리기 (Ctrl+Z)', icon('undo'), () => exec('undo'));
    tool(formatRow, '다시 하기', icon('redo'), () => exec('redo'));
    const syncBar = () => {
      formatRow.querySelectorAll('[data-name]').forEach(b => {
        let on = false;
        try { on = document.queryCommandState(b.dataset.name) && !(b.dataset.name === 'underline' && within('a')); } catch { /* 지원하지 않는 상태 */ }
        b.setAttribute('aria-pressed', on);
      });
      style.value = within('h1, h2') ? 'h2' : within('h3, h4') ? 'h3' : 'p';
      const px = within('[style*="font-size"]')?.style.fontSize.replace('px', '') || '';
      size.value = [...size.options].some(o => o.value === px) ? px : '';
      tableRow.hidden = !within('table');
    };

    // --- 4. 사진·동영상 ---
    const figure = (src, name = '') => {
      const f = make('figure', 'img');
      f.append(Object.assign(make('img'), { src, alt: name }), make('figcaption'));
      return f;
    };
    const uploadAll = async files => {
      for (const file of files) {
        if (!file.type.startsWith('image/')) continue;
        status.textContent = '사진을 올리는 중';
        const data = new FormData();
        data.append('image', file);
        try {
          const { url } = await post(uploadUrl, data);
          caret(insertBlock(figure(url, file.name.replace(/\.[^.]+$/, ''))));
          status.textContent = '사진을 넣었습니다. 사진을 누르면 크기와 위치를 바꿀 수 있습니다.';
        } catch (err) { status.textContent = ''; toast(err.message, true); }
      }
    };
    if (uploadUrl) {
      const picker = Object.assign(make('input'), { type: 'file', accept: 'image/*', multiple: true, hidden: true });
      picker.addEventListener('change', async () => { const files = [...picker.files]; picker.value = ''; await uploadAll(files); });
      root.append(picker);
      tool(insertRow, '사진 넣기', '사진', () => picker.click());
      page.addEventListener('dragover', e => { if (e.dataTransfer.types.includes('Files')) { e.preventDefault(); root.classList.add('drag'); } });
      page.addEventListener('dragleave', () => root.classList.remove('drag'));
      page.addEventListener('drop', e => {
        root.classList.remove('drag');
        if (e.dataTransfer.files.length) { e.preventDefault(); uploadAll([...e.dataTransfer.files]); }
      });
    }
    tool(insertRow, '유튜브 동영상 넣기', '동영상', async () => {
      const link = await ask('동영상 넣기', '유튜브 주소', '', '넣기');
      if (!link) return;
      const id = link.match(/(?:youtu\.be\/|[?&]v=|\/shorts\/|\/embed\/|\/live\/)([\w-]{11})/)?.[1];
      if (!id) { toast('유튜브 영상 주소를 확인해 주세요.', true); return; }
      const f = make('figure', 'video');
      f.append(Object.assign(make('iframe'), { src: `https://www.youtube-nocookie.com/embed/${id}`, title: '동영상' }));
      caret(insertBlock(f));
    });

    // 사진을 누르면 나오는 도구
    const photo = make('div', 'w-photo');
    photo.hidden = true;
    root.append(photo);
    let chosen = null;
    const choose = f => {
      chosen?.classList.remove('sel');
      chosen = f;
      photo.hidden = !f;
      if (!f) return;
      f.classList.add('sel');
      photo.querySelectorAll('[data-image]').forEach(b => { b.hidden = !f.classList.contains('img'); });
      const r = f.getBoundingClientRect(), base = root.getBoundingClientRect();
      photo.style.top = `${Math.max(r.top - base.top - 52, bar.offsetHeight + 4)}px`;
      photo.style.left = `${Math.max(0, Math.min(r.left - base.left + r.width / 2 - photo.offsetWidth / 2, base.width - photo.offsetWidth))}px`;
    };
    const photoTool = (label, run, image = true) => {
      const b = tool(photo, label, label, () => { run(chosen); changed(); choose(chosen?.isConnected ? chosen : null); });
      if (image) b.dataset.image = '';
    };
    const swap = (f, names, on) => { f.classList.remove(...names); if (on) f.classList.add(on); };
    [['작게', 'img-s'], ['보통', ''], ['크게', 'img-l']].forEach(([t, c]) => photoTool(t, f => swap(f, ['img-s', 'img-l'], c)));
    [['왼쪽', 'left'], ['가운데', ''], ['오른쪽', 'right']].forEach(([t, c]) => photoTool(t, f => swap(f, ['left', 'right'], c)));
    if (cover) photoTool('대표', f => { cover.value = f.querySelector('img').getAttribute('src'); markCover(); toast('목록에 보일 대표 이미지로 정했습니다.'); });
    photoTool('위로', f => f.previousElementSibling?.before(f), false);
    photoTool('아래로', f => f.nextElementSibling?.after(f), false);
    photoTool('삭제', f => f.remove(), false);
    const markCover = () => page.querySelectorAll('figure.img').forEach(f =>
      f.classList.toggle('cover', !!cover?.value && f.querySelector('img')?.getAttribute('src') === cover.value));
    page.addEventListener('click', e => choose(e.target.closest('figcaption') ? null : e.target.closest('figure')));
    document.addEventListener('click', e => { if (chosen && !root.contains(e.target)) choose(null); });
    addEventListener('resize', () => choose(null));

    // --- 5. 링크·인용·구분선·코드·표 ---
    tool(insertRow, '링크 (Ctrl+K)', '링크', () => addLink());
    const addLink = async () => {
      const old = within('a');
      const now = getSelection();
      const keep = (now.rangeCount && page.contains(now.anchorNode) ? now.getRangeAt(0) : range)?.cloneRange();
      let url = await ask('링크 넣기', '연결할 주소', old?.getAttribute('href') || 'https://');
      if (url === null) return;
      range = keep; page.blur(); restore();
      if (old) { const r = document.createRange(); r.selectNodeContents(old); getSelection().removeAllRanges(); getSelection().addRange(r); }
      if (!url || url === 'https://') { exec('unlink'); return; }
      if (!/^(https?:\/\/|\/|#|mailto:)/i.test(url)) url = `https://${url}`;
      if (getSelection().isCollapsed) {
        const a = Object.assign(make('a', '', url), { href: url });
        getSelection().getRangeAt(0).insertNode(a); caret(a, true); changed();
      } else exec('createLink', url);
    };
    tool(insertRow, '인용구', '인용구', () => { const q = make('blockquote'); q.innerHTML = '<p><br></p>'; insertBlock(q); caret(q.firstChild); });
    tool(insertRow, '강조 인용구', '강조 인용', () => { const q = make('blockquote', 'q2'); q.innerHTML = '<p><br></p>'; insertBlock(q); caret(q.firstChild); });
    tool(insertRow, '구분선', '구분선', () => caret(insertBlock(make('hr'))));
    tool(insertRow, '짧은 구분선', '짧은 선', () => caret(insertBlock(make('hr', 'short'))));
    tool(insertRow, '코드', '코드', () => { const pre = make('pre'), code = make('code'); code.innerHTML = '<br>'; pre.append(code); insertBlock(pre); caret(code); });
    tool(insertRow, '표', '표', () => {
      const t = make('table'), body = make('tbody');
      t.append(body);
      for (let i = 0; i < 3; i++) { const tr = make('tr'); for (let j = 0; j < 3; j++) { const td = make(i ? 'td' : 'th'); td.innerHTML = '<br>'; tr.append(td); } body.append(tr); }
      insertBlock(t); caret(t.querySelector('th'));
    });
    const tableRow = make('div', 'w-row w-table');
    tableRow.hidden = true;
    bar.append(tableRow);
    const cellTool = (label, run) => tool(tableRow, label, label, () => {
      const cell = within('td, th'), table = within('table');
      if (cell) { run(cell, cell.parentElement, table); if (!table.querySelector('td, th')) table.remove(); changed(); syncBar(); }
    });
    const blank = tag => { const c = make(tag); c.innerHTML = '<br>'; return c; };
    cellTool('줄 추가', (c, tr) => { const row = make('tr'); [...tr.children].forEach(() => row.append(blank('td'))); tr.after(row); });
    cellTool('칸 추가', (c, tr, t) => { const i = c.cellIndex; t.querySelectorAll('tr').forEach(r => r.children[i]?.after(blank(r.children[i].tagName))); });
    cellTool('줄 삭제', (c, tr) => tr.remove());
    cellTool('칸 삭제', (c, tr, t) => { const i = c.cellIndex; t.querySelectorAll('tr').forEach(r => r.children[i]?.remove()); });
    cellTool('표 삭제', (c, tr, t) => t.remove());

    // --- 6. 키보드·붙여넣기 ---
    page.addEventListener('keydown', e => {
      const mod = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
      if (mod && k === 'k') { e.preventDefault(); addLink(); }
      if ((e.key === 'Delete' || e.key === 'Backspace') && chosen && !e.target.closest('figcaption')) { e.preventDefault(); chosen.remove(); choose(null); changed(); return; }
      if (e.key === 'Tab' && within('td, th')) {
        e.preventDefault();
        const cells = [...within('table').querySelectorAll('td, th')], next = cells[cells.indexOf(within('td, th')) + (e.shiftKey ? -1 : 1)];
        if (next) caret(next, true);
      }
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        if (within('figcaption')) { e.preventDefault(); const f = within('figure'); caret(f.nextElementSibling || insertAfter(f)); return; }
        const pre = within('pre');
        if (pre) {  // 코드 안에서는 줄바꿈. 빈 줄에서 한 번 더 누르면 밖으로
          e.preventDefault();
          const code = pre.querySelector('code') || pre;
          const lines = code.innerHTML.replace(/<br>/g, '\n');
          if (atEnd(code) && /\n\n$/.test(lines)) { code.innerHTML = lines.replace(/\n+$/, '') || '<br>'; caret(insertAfter(pre)); } else document.execCommand('insertLineBreak');
          changed(); return;
        }
        const quote = within('blockquote'), p = within('p');
        if (quote && p && !p.textContent.trim()) {  // 인용구의 빈 줄에서 Enter: 밖으로
          e.preventDefault();
          if (quote.children.length > 1) p.remove();
          caret(insertAfter(quote)); changed();
        }
      }
    });
    const insertAfter = el => { const p = make('p'); p.innerHTML = '<br>'; el.after(p); return p; };
    const atEnd = el => { const r = getSelection().getRangeAt(0).cloneRange(); r.setEnd(el, el.childNodes.length); return !r.toString().trim(); };

    page.addEventListener('paste', e => {
      const files = [...e.clipboardData.files];
      const html = e.clipboardData.getData('text/html'), text = e.clipboardData.getData('text/plain');
      if (files.length && !html.includes('<p') && uploadUrl) { e.preventDefault(); uploadAll(files); return; }
      e.preventDefault();
      if (within('pre') || within('figcaption') || !html) document.execCommand('insertText', false, text);
      else document.execCommand('insertHTML', false, cleanPaste(html));
      tidy(); changed();
    });
    /** 다른 곳에서 복사한 글: 글자·링크·사진·제목·목록·표만 남김 (서버에서도 다시 검사) */
    const KEEP = /^(P|BR|B|STRONG|I|EM|U|S|DEL|A|H[1-4]|UL|OL|LI|BLOCKQUOTE|PRE|CODE|HR|IMG|TABLE|THEAD|TBODY|TR|TH|TD|FIGURE|FIGCAPTION)$/;
    const cleanPaste = html => {
      const doc = new DOMParser().parseFromString(html, 'text/html');
      doc.querySelectorAll('script, style, meta, link, title, template, svg, iframe, object').forEach(el => el.remove());
      [...doc.body.querySelectorAll('*')].reverse().forEach(el => {
        const fake = el.tagName === 'B' && /font-weight:\s*(normal|400)/.test(el.getAttribute('style') || '');  // 구글 문서
        const isBlock = /^(DIV|SECTION|ARTICLE)$/.test(el.tagName) && !el.querySelector('p, div, ul, ol, table, h1, h2, h3, h4, blockquote, pre, figure');
        if (isBlock) { const p = doc.createElement('p'); p.append(...el.childNodes); el.replaceWith(p); return; }
        if (!KEEP.test(el.tagName) || fake) { el.replaceWith(...el.childNodes); return; }
        [...el.attributes].forEach(a => { if (!['href', 'src', 'alt', 'colspan', 'rowspan'].includes(a.name)) el.removeAttribute(a.name); });
        if (el.tagName === 'IMG' && !/^https?:|^\//.test(el.getAttribute('src') || '')) el.remove();
      });
      return doc.body.innerHTML;
    };

    // --- 7. 정리·저장 ---
    /** 사진·동영상을 편집할 수 있는 덩어리로 만들고, 맨 끝에 항상 빈 문단을 둠 */
    const tidy = () => {
      page.querySelectorAll('img').forEach(img => {
        if (img.closest('figure') || img.closest('table, a')) return;
        const f = figure(img.getAttribute('src'), img.alt), host = img.closest('p, div');
        if (host && host !== page && host.parentElement) { host.after(f); img.remove(); if (!host.textContent.trim() && !host.querySelector('img')) host.remove(); } else img.replaceWith(f);
      });
      page.querySelectorAll('figure').forEach(f => {
        f.contentEditable = 'false';
        if (f.querySelector('img') && !f.querySelector('figcaption')) f.append(make('figcaption'));
        const cap = f.querySelector('figcaption');
        if (cap) { cap.contentEditable = 'true'; cap.dataset.placeholder = '사진 설명'; }
      });
      if (!page.firstElementChild) page.innerHTML = '<p><br></p>';
      if (!/^(P|H[1-4]|UL|OL)$/.test(page.lastElementChild.tagName)) { const p = make('p'); p.innerHTML = '<br>'; page.append(p); }
      markCover();
    };
    const value = () => {
      const copy = page.cloneNode(true);
      copy.querySelectorAll('figcaption').forEach(c => { if (!c.textContent.trim()) c.remove(); });
      copy.querySelectorAll('[contenteditable], [data-placeholder]').forEach(el => { el.removeAttribute('contenteditable'); el.removeAttribute('data-placeholder'); });
      copy.querySelectorAll('.sel, .cover').forEach(el => el.classList.remove('sel', 'cover'));
      while (copy.lastElementChild?.matches('p') && !copy.lastElementChild.textContent.trim() && !copy.lastElementChild.querySelector('img')) copy.lastElementChild.remove();
      return copy.innerHTML.replaceAll('\u200b', '');
    };
    const isEmpty = () => !page.textContent.trim() && !page.querySelector('img, iframe, hr, table');

    const key = 'draft:' + location.pathname + location.search + ':' + area.name;
    const store = extra => {
      try {
        localStorage[key] = JSON.stringify({ html: value(), title: titleInput?.value || '', ...extra });
        return true;
      } catch { return false; }
    };
    let dirty = false, timer;
    const changed = () => {
      dirty = true;
      page.classList.toggle('blank', isEmpty());
      area.value = value();
      clearTimeout(timer);
      timer = setTimeout(() => { if (store()) status.textContent = '이 브라우저에 임시 저장했습니다.'; }, 700);
    };
    tidy();
    page.classList.toggle('blank', isEmpty());
    const original = value();
    area.value = original;

    let draft = null;
    try { draft = JSON.parse(localStorage[key] || 'null'); } catch { /* 무시 */ }
    if (draft?.html && draft.html !== original) {
      const note = make('div', 'w-draft', '저장하지 않은 글이 남아 있습니다.');
      const add = (text, run) => { const b = make('button', '', text); b.type = 'button'; b.addEventListener('click', () => { run(); note.remove(); }); note.append(b); };
      add('불러오기', () => {
        // 브라우저에 저장된 값도 화면에 넣기 전에 정리
        const doc = new DOMParser().parseFromString(draft.html, 'text/html');
        doc.querySelectorAll('script, style, object, embed').forEach(el => el.remove());
        doc.querySelectorAll('*').forEach(el => [...el.attributes].forEach(a => { if (a.name.startsWith('on')) el.removeAttribute(a.name); }));
        page.replaceChildren(...doc.body.childNodes);
        if (titleInput && draft.title) { titleInput.value = draft.title; titleInput.dispatchEvent(new Event('input')); }
        tidy(); changed();
      });
      add('지우기', () => localStorage.removeItem(key));
      root.before(note);
    }
    page.addEventListener('input', () => { if (!page.firstElementChild) tidy(); changed(); });
    titleInput?.addEventListener('input', changed);

    form.addEventListener('submit', e => {
      area.value = value();
      if (area.closest('.w-form') && isEmpty()) { e.preventDefault(); toast('본문을 입력해 주세요.', true); return; }
      clearTimeout(timer);
      if (dirty) store({ submitted: true });
      dirty = false;
    });
    addEventListener('beforeunload', e => { if (dirty) e.preventDefault(); });
    document.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's' && form.contains(e.target)) {
        e.preventDefault();
        const publish = form.querySelector('[data-publish]');
        publish && !form.dataset.editing ? publish.click() : form.requestSubmit();
      }
    });
  }

  // --- 글쓰기 화면: 제목 칸 자동 높이, 발행 창 ---
  const form = document.querySelector('.w-form');
  if (!form) return;
  const title = form.querySelector('.w-title');
  const grow = () => { title.style.height = 'auto'; title.style.height = `${title.scrollHeight}px`; };
  title.addEventListener('input', () => { title.value = title.value.replace(/\n/g, ' '); grow(); });
  title.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); form.querySelector('.w-page').focus(); } });
  addEventListener('resize', grow);
  grow();
  const panel = form.querySelector('dialog');
  form.querySelector('[data-publish]').addEventListener('click', () => {
    if (!title.value.trim()) { window.site.toast('제목을 입력해 주세요.', true); title.focus(); return; }
    panel.showModal();
  });
  panel.querySelector('[data-close]').addEventListener('click', () => panel.close());
  if (panel.querySelector('.errors')) panel.showModal();
})();
