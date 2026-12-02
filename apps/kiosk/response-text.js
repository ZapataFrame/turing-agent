// A deliberately small text renderer: no HTML, Markdown engine or remote fetch.
export function safeLink(label, url, { document: localDocument = false } = {}) {
  let parsed;
  try { parsed = new URL(url, location.origin); } catch { return null; }
  const localPdf = localDocument && parsed.origin === location.origin
    && /^\/api\/documents\/[1-9]\d*\/original\.pdf$/.test(parsed.pathname)
    && /^#page=[1-9]\d*$/.test(parsed.hash) && !parsed.search;
  if ((!localPdf && parsed.protocol !== 'https:') || parsed.username || parsed.password) return null;
  const anchor = document.createElement('a');
  anchor.textContent = label;
  anchor.href = parsed.href;
  anchor.target = '_blank';
  anchor.rel = 'noopener noreferrer';
  if (!localPdf) anchor.dataset.external = '';
  return anchor;
}

function inline(parent, text, link) {
  const pattern = /\[([^\]\n]+)\]\((https:\/\/[^\s<>]+?)\)|https:\/\/[^\s<>]+/g;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    parent.append(text.slice(last, match.index));
    let url = match[2] || match[0];
    let suffix = '';
    if (!match[2]) {
      while (/[.,;:!?]$/.test(url) || (url.endsWith(')') && (url.match(/\)/g)||[]).length > (url.match(/\(/g)||[]).length)) {
        suffix = url.at(-1) + suffix;
        url = url.slice(0,-1);
      }
    }
    const anchor = link(match[1] || url, url);
    parent.append(anchor || document.createTextNode(match[2] ? match[0] : url), suffix);
    last = match.index + match[0].length;
  }
  parent.append(text.slice(last));
}

export function renderText(root, text, link = safeLink) {
  root.replaceChildren();
  let paragraph = null, list = null, listType = null;
  for (const line of text.split('\n')) {
    if (!line.trim()) { paragraph = null; list = null; listType = null; continue; }
    const item = line.match(/^\s*(?:([-*•]) |(\d+)\. )(.*)$/);
    if (item) {
      paragraph = null;
      const type = item[2] ? 'ol' : 'ul';
      if (listType !== type) { list = document.createElement(type); root.append(list); listType = type; }
      const li = document.createElement('li');
      if (item[2]) li.value = Number(item[2]);
      inline(li, item[3], link);
      list.append(li);
    } else {
      list = null; listType = null;
      if (!paragraph) { paragraph = document.createElement('p'); root.append(paragraph); }
      else paragraph.append('\n');
      inline(paragraph, line, link);
    }
  }
}
