const paths = {
  book: '<path d="M12 5c-3-2-6-2-10-1v14c4-1 7-1 10 1 3-2 6-2 10-1V4c-4-1-7-1-10 1Zm0 0v14"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.6 9a2.5 2.5 0 0 1 5 .2c0 1.7-2.6 2.1-2.6 4M12 16h.01"/>',
  home: '<path d="m3 10 9-7 9 7M5 9.5V21h14V9.5M10 21v-6h4v6"/>',
  layers: '<path d="m3 8 9-5 9 5-9 5Zm0 4.5 9 5 9-5M3 17l9 5 9-5"/>',
  cut: '<path d="m3 7 9-4 9 4-9 4Zm1 6v4l8 4 8-4v-4M12 11v3m0 3v4"/>',
  cube: '<path d="m3.8 7 8.2-4.7L20.2 7v10L12 21.7 3.8 17Zm0 0 8.2 4.8 8.2-4.8M12 11.8v9.9"/>',
  tag: '<path d="M3 5h8l10 9-7 7L3 10Z"/><circle cx="7.6" cy="8.5" r="1.2"/>',
  sound: '<path d="M4 9h4l5-4v14l-5-4H4Zm12 0a4 4 0 0 1 0 6m2-8a7 7 0 0 1 0 10"/>',
  expand: '<path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>',
  fit: '<path d="M3 8V3h5m8 0h5v5m0 8v5h-5m-8 0H3v-5"/><circle cx="12" cy="12" r="3"/>',
  orbit:
    '<ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(-33 12 12)"/><path d="M7 10C6 7 6.4 4.6 8 3.7c2.7-1.6 6.6 2.3 9 7.7 1.8 4.4 1.6 8.1-.4 9.1-2.3 1.2-5.6-1.4-7.8-5.1"/><circle cx="12" cy="12" r="1"/>',
  hand: '<path d="M7.4 12V6a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-5a1.5 1.5 0 0 1 3 0v6-3a1.5 1.5 0 0 1 3 0v6c0 4.6-2.6 7-6.2 7-3 0-4.5-1.2-6.1-3.3L3.8 13a1.6 1.6 0 0 1 2.4-2.1l1.2 1.6Z"/>',
  zoomIn: '<circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6M7 10h6m-3-3v6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  eye: '<path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z"/><circle cx="12" cy="12" r="2.8"/>',
  eyeOff:
    '<path d="m3 3 18 18M9 6.5c1-.3 2-.5 3-.5 6.5 0 10 6 10 6a20 20 0 0 1-3.7 3.8M6 7.7A18 18 0 0 0 2 12s3.5 6 10 6c1.3 0 2.5-.2 3.5-.6"/>',
  right: '<path d="m9 5 7 7-7 7"/>',
  left: '<path d="m15 5-7 7 7 7"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  reset: '<path d="M4 4v6h6M4.5 9.5a8 8 0 1 1-.3 5"/>',
  notebook:
    '<path d="M6 3h13v18H6c-1 0-2-1-2-2V5c0-1 1-2 2-2Zm2 0v18m3-13h5m-5 4h4"/>',
  mouse: '<rect x="6" y="2" width="12" height="20" rx="6"/><path d="M12 6v4"/>',
  target:
    '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>',
};
export function icon(key) {
  return (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    paths[key] +
    "</svg>"
  );
}
export function mountIcons(root = document) {
  root.querySelectorAll("i[data-icon]").forEach((i) => {
    i.outerHTML = icon(i.dataset.icon);
  });
}
