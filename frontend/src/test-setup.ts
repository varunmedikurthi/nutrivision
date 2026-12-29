// The test browser (jsdom) has no matchMedia.
window.matchMedia ??= (() => ({ matches: false })) as unknown as typeof window.matchMedia;
