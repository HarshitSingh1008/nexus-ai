"""JavaScript evaluation payloads for Native Chromium CDP controller."""

from __future__ import annotations

JS_SOM_COLLECT = r"""
((maxEls) => {
  const prev = document.querySelectorAll('[data-nexus-mark]');
  for (const el of prev) el.removeAttribute('data-nexus-mark');

  const vw = window.innerWidth || document.documentElement.clientWidth || 1280;
  const vh = window.innerHeight || document.documentElement.clientHeight || 720;

  function isVisible(el) {
    if (!el || !el.getBoundingClientRect) return false;
    const st = window.getComputedStyle(el);
    if (!st || st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity || '1') <= 0.02) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) return false;
    if (r.bottom < 0 || r.right < 0 || r.top > vh || r.left > vw) return false;
    return true;
  }

  function getLabel(el) {
    let base = '';
    const aria = el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('placeholder') || '';
    if (aria.trim()) base = aria.trim().slice(0, 60);
    else if (el.id) {
      const lbl = document.querySelector('label[for="' + CSS.escape(el.id) + '"]');
      if (lbl && lbl.innerText) base = lbl.innerText.trim().slice(0, 60);
    }
    if (!base) {
      base = (el.innerText || el.value || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60);
    }
    if (el.tagName && el.tagName.toLowerCase() === 'select') {
      const opts = Array.from(el.options || []).map(o => (o.text || o.value || '').trim()).filter(Boolean).slice(0, 8);
      const cur = el.selectedIndex >= 0 && el.options[el.selectedIndex] ? (el.options[el.selectedIndex].text || '').trim() : '';
      return (base + ' [select: ' + cur + ' | options: ' + opts.join(', ') + ']').trim().slice(0, 110);
    }
    return base;
  }

  function getRole(el) {
    const r = (el.getAttribute('role') || '').toLowerCase();
    if (r) return r;
    const tag = el.tagName.toLowerCase();
    if (tag === 'a') return 'hyperlink';
    if (tag === 'button') return 'button';
    if (tag === 'select') return 'combobox';
    if (tag === 'textarea') return 'edit';
    if (tag === 'input') {
      const t = (el.type || 'text').toLowerCase();
      if (t === 'checkbox') return 'checkbox';
      if (t === 'radio') return 'radiobutton';
      if (t === 'submit' || t === 'button' || t === 'reset') return 'button';
      return 'edit';
    }
    if (el.isContentEditable) return 'edit';
    return 'button';
  }

  const modals = Array.from(document.querySelectorAll('[role="dialog"], [aria-modal="true"], dialog[open]')).filter(isVisible);
  if (modals.length === 0) {
    for (const el of document.querySelectorAll('div, section')) {
      const st = window.getComputedStyle(el);
      if (st.position === 'fixed' && parseInt(st.zIndex || '0', 10) >= 10 && isVisible(el)) {
        const r = el.getBoundingClientRect();
        if (r.width >= vw * 0.3 && r.height >= vh * 0.2) modals.push(el);
      }
    }
  }
  const activeModal = modals.length ? modals[modals.length - 1] : null;

  const sel = [
    'a[href]', 'button', 'input:not([type="hidden"])', 'textarea', 'select',
    '[role="button"]', '[role="link"]', '[role="textbox"]', '[role="combobox"]',
    '[role="checkbox"]', '[role="radio"]', '[role="tab"]', '[role="menuitem"]',
    '[contenteditable="true"]', '[onclick]'
  ].join(',');

  const seen = new Set();
  const items = [];
  for (const el of document.querySelectorAll(sel)) {
    if (seen.has(el) || !isVisible(el)) continue;
    seen.add(el);
    const r = el.getBoundingClientRect();
    const cx = Math.round(r.left + r.width / 2);
    const cy = Math.round(r.top + r.height / 2);
    const inModal = Boolean(activeModal && activeModal.contains(el));
    items.push({
      el,
      inModal,
      cx,
      cy,
      rect: { x: Math.round(r.left), y: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height) },
      name: getLabel(el),
      role: getRole(el),
      tag: el.tagName.toLowerCase(),
      checked: typeof el.checked === 'boolean' ? el.checked : (el.getAttribute('aria-checked') === 'true' ? true : null),
      value: (el.value !== undefined ? String(el.value) : '').slice(0, 60)
    });
  }

  items.sort((a, b) => {
    if (a.inModal !== b.inModal) return a.inModal ? -1 : 1;
    const bandA = Math.floor(a.cy / 40);
    const bandB = Math.floor(b.cy / 40);
    if (bandA !== bandB) return bandA - bandB;
    return a.cx - b.cx;
  });

  const out = [];
  const limit = Math.max(1, Math.min(Number(maxEls) || 40, 60));
  for (let i = 0; i < items.length && out.length < limit; i++) {
    const it = items[i];
    const id = out.length + 1;
    it.el.setAttribute('data-nexus-mark', String(id));
    out.push({
      id,
      name: it.name,
      role: it.role,
      tag: it.tag,
      cx: it.cx,
      cy: it.cy,
      rect: it.rect,
      in_modal: it.inModal,
      checked: it.checked,
      value: it.value
    });
  }

  return {
    elements: out,
    url: location.href,
    title: document.title,
    scroll_y: Math.round(window.scrollY || window.pageYOffset || 0),
    dpr: window.devicePixelRatio || 1,
    viewport_w: vw,
    viewport_h: vh,
    outer_w: window.outerWidth || vw,
    outer_h: window.outerHeight || vh
  };
})
"""

JS_LOCATE_ELEMENT = r"""
((spec) => {
  let el = null;
  if (spec.mark_id !== undefined && spec.mark_id !== null) {
    el = document.querySelector('[data-nexus-mark="' + String(spec.mark_id) + '"]');
  }
  if (!el && spec.target) {
    const want = String(spec.target).trim().toLowerCase();
    const sel = 'a[href],button,input:not([type="hidden"]),textarea,select,[role="button"],[role="link"],[role="textbox"],[role="combobox"],[role="checkbox"],[role="tab"],[contenteditable="true"],[onclick]';
    const cands = Array.from(document.querySelectorAll(sel));
    const labelOf = (node) => {
      const a = node.getAttribute('aria-label') || node.getAttribute('title') || node.getAttribute('placeholder') || '';
      if (a.trim()) return a.trim().toLowerCase();
      if (node.id) {
        const l = document.querySelector('label[for="' + CSS.escape(node.id) + '"]');
        if (l && l.innerText) return l.innerText.trim().toLowerCase();
      }
      return (node.innerText || node.value || node.textContent || '').replace(/\s+/g, ' ').trim().toLowerCase();
    };
    el = cands.find(n => labelOf(n) === want) || cands.find(n => labelOf(n).includes(want)) || null;
  }
  if (!el) return { found: false };
  if (spec.click_fallback) {
    el.click();
  }
  const r0 = el.getBoundingClientRect();
  const vh = window.innerHeight || document.documentElement.clientHeight || 720;
  if (r0.top < 0 || r0.bottom > vh) {
    el.scrollIntoView({ block: 'center', inline: 'center' });
  }
  const r = el.getBoundingClientRect();
  return {
    found: true,
    cx: Math.round(r.left + r.width / 2),
    cy: Math.round(r.top + r.height / 2),
    rect: { x: Math.round(r.left), y: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height) },
    tag: el.tagName.toLowerCase(),
    role: (el.getAttribute('role') || el.tagName).toLowerCase(),
    name: (el.getAttribute('aria-label') || el.innerText || el.value || '').replace(/\s+/g, ' ').trim().slice(0, 80),
    checked: typeof el.checked === 'boolean' ? el.checked : (el.getAttribute('aria-checked') === 'true' ? true : null),
    is_select: el.tagName.toLowerCase() === 'select',
    editable: Boolean(el.isContentEditable || ['input', 'textarea'].includes(el.tagName.toLowerCase()) || el.getAttribute('role') === 'textbox'),
    dpr: window.devicePixelRatio || 1,
    outer_w: window.outerWidth || window.innerWidth,
    outer_h: window.outerHeight || window.innerHeight,
    inner_w: window.innerWidth,
    inner_h: window.innerHeight,
    url: location.href,
    title: document.title
  };
})
"""

JS_PREPARE_EDITABLE = r"""
((spec) => {
  let el = null;
  if (spec.mark_id !== undefined && spec.mark_id !== null) {
    el = document.querySelector('[data-nexus-mark="' + String(spec.mark_id) + '"]');
  }
  if (!el && spec.target) {
    const want = String(spec.target).trim().toLowerCase();
    const cands = Array.from(document.querySelectorAll('input:not([type="hidden"]),textarea,select,[role="textbox"],[contenteditable="true"]'));
    const labelOf = (n) => {
      const a = n.getAttribute('aria-label') || n.getAttribute('placeholder') || n.getAttribute('title') || '';
      if (a.trim()) return a.trim().toLowerCase();
      if (n.id) {
        const l = document.querySelector('label[for="' + CSS.escape(n.id) + '"]');
        if (l && l.innerText) return l.innerText.trim().toLowerCase();
      }
      return (n.innerText || n.value || n.name || n.id || '').trim().toLowerCase();
    };
    el = cands.find(n => labelOf(n) === want) || cands.find(n => labelOf(n).includes(want)) || null;
  }
  if (!el) {
    el = document.activeElement;
  }
  if (!el || el === document.body || el === document.documentElement) {
    return { ok: false, error: 'No editable DOM element focused or matched.' };
  }
  const tag = el.tagName.toLowerCase();
  const isCe = Boolean(el.isContentEditable || el.getAttribute('role') === 'textbox');
  const isInput = tag === 'input' || tag === 'textarea';
  if (!isCe && !isInput) {
    return { ok: false, error: 'Target element <' + tag + '> is not editable.' };
  }
  el.scrollIntoView({ block: 'center', inline: 'center' });
  el.focus();
  if (spec.clear_first) {
    if (isInput) {
      el.value = '';
      el.dispatchEvent(new Event('input', { bubbles: true }));
    } else {
      el.textContent = '';
      el.dispatchEvent(new InputEvent('input', { bubbles: true, inputType: 'deleteContentBackward' }));
    }
  }
  if (spec.fallback_text !== undefined && spec.fallback_text !== null) {
    const val = String(spec.fallback_text);
    if (isInput) {
      el.value = val;
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    } else {
      el.textContent = val;
      el.dispatchEvent(new InputEvent('input', { bubbles: true, data: val, inputType: 'insertText' }));
    }
  }
  const r = el.getBoundingClientRect();
  const cur = isInput ? String(el.value || '') : String(el.innerText || el.textContent || '');
  return {
    ok: true,
    is_contenteditable: isCe,
    current_text: cur,
    cx: Math.round(r.left + r.width / 2),
    cy: Math.round(r.top + r.height / 2),
    tag,
    dpr: window.devicePixelRatio || 1,
    outer_h: window.outerHeight || window.innerHeight,
    inner_h: window.innerHeight
  };
})
"""

JS_SELECT_OPTION = r"""
((spec) => {
  let el = null;
  if (spec.mark_id !== undefined && spec.mark_id !== null) {
    el = document.querySelector('[data-nexus-mark="' + String(spec.mark_id) + '"]');
  }
  if (!el && spec.target) {
    const want = String(spec.target).trim().toLowerCase();
    const selects = Array.from(document.querySelectorAll('select'));
    const labelOf = (n) => {
      const a = n.getAttribute('aria-label') || '';
      if (a.trim()) return a.trim().toLowerCase();
      if (n.id) {
        const l = document.querySelector('label[for="' + CSS.escape(n.id) + '"]');
        if (l && l.innerText) return l.innerText.trim().toLowerCase();
      }
      return (n.name || n.id || '').trim().toLowerCase();
    };
    el = selects.find(n => labelOf(n) === want) || selects.find(n => labelOf(n).includes(want)) || null;
  }
  if (!el && document.activeElement && document.activeElement.tagName && document.activeElement.tagName.toLowerCase() === 'select') {
    el = document.activeElement;
  }
  const wantOpt = String(spec.text || '').trim().toLowerCase();
  if (!el && wantOpt) {
    const selects = Array.from(document.querySelectorAll('select'));
    el = selects.find(s => Array.from(s.options || []).some(o => (o.text || '').trim().toLowerCase() === wantOpt || (o.value || '').trim().toLowerCase() === wantOpt)) || null;
  }
  if (!el || el.tagName.toLowerCase() !== 'select') {
    return { ok: false, error: 'Target <select> not found' };
  }
  const opts = Array.from(el.options || []);
  let idx = opts.findIndex(o => (o.text || '').trim().toLowerCase() === wantOpt || (o.value || '').trim().toLowerCase() === wantOpt);
  if (idx < 0) {
    idx = opts.findIndex(o => (o.text || '').trim().toLowerCase().includes(wantOpt) || (o.value || '').trim().toLowerCase().includes(wantOpt));
  }
  if (idx < 0) {
    return { ok: false, is_select: true, error: 'Option "' + spec.text + '" not found in <select>' };
  }
  el.selectedIndex = idx;
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
  const r = el.getBoundingClientRect();
  return {
    ok: true,
    selected_value: el.value,
    selected_text: opts[idx].text,
    cx: Math.round(r.left + r.width / 2),
    cy: Math.round(r.top + r.height / 2),
    dpr: window.devicePixelRatio || 1,
    outer_h: window.outerHeight || window.innerHeight,
    inner_h: window.innerHeight
  };
})
"""

JS_SCROLL_AND_READ = r"""
((deltaPx) => {
  window.scrollBy(0, Number(deltaPx) || 600);
  const sy = Math.round(window.scrollY || window.pageYOffset || 0);
  const maxY = Math.max(0, Math.round((document.documentElement.scrollHeight || 0) - (window.innerHeight || 0)));
  return {
    scroll_y: sy,
    max_scroll_y: maxY,
    at_bottom: sy >= maxY - 4,
    visible_text: (document.body ? (document.body.innerText || '') : '').slice(0, 6000),
    title: document.title,
    url: location.href
  };
})
"""

JS_READ_TEXT = r"""
(() => {
  function isVisuallyHidden(el) {
    if (!el) return true;
    const st = window.getComputedStyle(el);
    if (!st || st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity || '1') <= 0.02) return true;
    if (parseFloat(st.fontSize || '12') < 3) return true;
    if (st.color && st.backgroundColor && st.backgroundColor !== 'rgba(0, 0, 0, 0)' && st.backgroundColor !== 'transparent' && st.color === st.backgroundColor) return true;
    const r = el.getBoundingClientRect();
    if (r.width <= 1 && r.height <= 1 && st.overflow === 'hidden') return true;
    return false;
  }
  const parts = [];
  if (document.body) {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
    let node;
    while ((node = w.nextNode())) {
      const t = (node.nodeValue || '').trim();
      if (!t) continue;
      if (isVisuallyHidden(node.parentElement)) continue;
      parts.push(t);
    }
  }
  return {
    text: parts.join('\n'),
    title: document.title,
    url: location.href,
    scroll_y: Math.round(window.scrollY || window.pageYOffset || 0)
  };
})()
"""

JS_VIDEO_TELEMETRY = r"""
(() => {
  const vids = Array.from(document.querySelectorAll('video'));
  if (!vids.length) return { found: false };
  const playing = vids.find(v => !v.paused && v.duration > 0) || vids[0];
  return {
    found: true,
    duration: Number(playing.duration || 0),
    currentTime: Number(playing.currentTime || 0),
    paused: Boolean(playing.paused),
    ended: Boolean(playing.ended),
    src: String(playing.currentSrc || playing.src || '')
  };
})()
"""
