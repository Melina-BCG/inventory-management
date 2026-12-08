# Verification helpers

## Horizontal overflow check

Screenshots miss overflow that happens off-screen, and element bounding boxes miss overflowing *text*: a 28px figure in a 70px column overflows without any element being wider than the viewport. This check hides elements one at a time and watches the page's `scrollWidth`, so it finds the culprit whatever the cause.

Run it in the browser (Playwright `browser_evaluate`, or paste it into DevTools) on each route at 375px and 1024px:

```js
() => {
  const doc = document.documentElement
  const base = doc.scrollWidth
  if (base <= doc.clientWidth) return { ok: true, scrollWidth: base }
  const path = []
  const probe = (el, depth) => {
    if (depth > 12) return
    for (const c of el.children) {
      const prev = c.style.display
      c.style.display = 'none'
      const w = doc.scrollWidth
      c.style.display = prev
      if (w < base) {
        const cs = getComputedStyle(c)
        path.push(`${'  '.repeat(depth)}${c.tagName.toLowerCase()}.${String(c.className.baseVal ?? c.className).trim().replace(/\s+/g, '.')}` +
          ` width=${Math.round(c.getBoundingClientRect().width)} scrollWidth=${c.scrollWidth}` +
          (cs.display.includes('grid') ? ` columns=${cs.gridTemplateColumns}` : ''))
        probe(c, depth + 1)
        return // follow one culprit at a time; fix it and run again
      }
    }
  }
  probe(document.body, 0)
  return { ok: false, scrollWidth: base, viewport: doc.clientWidth, path }
}
```

Read the path from the top down. The deepest element whose `scrollWidth` exceeds its `width` is the usual fix point, often a grid parent with fixed `columns=` values.

## Route sweep

To check every route without full reloads in a Vue Router app, push each path and wait for it to render:

```js
async () => {
  const res = {}
  for (const r of ['/', '/inventory', '/orders']) {   // the app's routes
    history.pushState({}, '', r)
    dispatchEvent(new PopStateEvent('popstate'))
    await new Promise(x => setTimeout(x, 1000))
    res[r] = document.documentElement.scrollWidth
  }
  return { viewport: document.documentElement.clientWidth, scrollWidthByRoute: res }
}
```

Any value above the viewport width needs the overflow check above.
