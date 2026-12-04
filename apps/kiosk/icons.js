// Small authored SVG set shared by message actions and presentation controls.
const paths = {
  characters: ['M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2', 'M9 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z', 'M17 4a4 4 0 0 1 0 8m5 9v-2a4 4 0 0 0-3-3.87'],
  copy: ['M9 9h11v11H9z', 'M15 5V4H4v11h1'],
  check: ['m5 12 4 4L19 6'],
  volume: ['M11 4 6 8H3v8h3l5 4V4Z', 'M15 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14'],
  muted: ['M11 4 6 8H3v8h3l5 4V4Z', 'm16 9 6 6m0-6-6 6'],
  stop: ['M6 6h12v12H6z'],
  send: ['M5 12h14', 'm13 6 6 6-6 6'],
  microphone: ['M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0V5Z', 'M5 10v2a7 7 0 0 0 14 0v-2', 'M12 19v3m-4 0h8'],
  recording: ['M7 10v4', 'M12 7v10', 'M17 9v6'],
  lock: ['M5 10h14v11H5z', 'M8 10V7a4 4 0 0 1 8 0v3m-4 5v2'],
};
export function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');
  for (const d of paths[name]) {
    const path = document.createElementNS(svg.namespaceURI, 'path');
    path.setAttribute('d', d);
    svg.append(path);
  }
  return svg;
}
