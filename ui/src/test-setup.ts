// jsdom has no Web Animations: Svelte's transitions (a done task fading out)
// call element.animate. A stand-in that finishes at once.
if (typeof Element !== 'undefined' && !Element.prototype.animate) {
  Element.prototype.animate = function () {
    const a = { onfinish: null as null | (() => void), cancel() {}, finished: Promise.resolve(), currentTime: 0, play() {}, pause() {} }
    setTimeout(() => a.onfinish?.(), 0)
    return a as unknown as Animation
  }
}

// Nor ResizeObserver (bind:clientWidth): one that never reports.
if (typeof globalThis.ResizeObserver === 'undefined') {
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as unknown as typeof ResizeObserver
}
