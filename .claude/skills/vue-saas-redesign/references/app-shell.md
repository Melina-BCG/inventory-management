# App shell reference

A sidebar and top bar shell for Vue 3 (Composition API). Adapt the names to the app. If the app uses `<script setup>`, convert accordingly, and match whichever style the existing components use.

## Template skeleton

```vue
<template>
  <div :class="['app-shell', { 'is-collapsed': iconsOnly, 'is-overlay': overlayOpen }]">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">C</span>
        <span class="brand-text">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-sub">{{ t('nav.subtitle') }}</span>
        </span>
      </div>

      <nav class="sidebar-nav" aria-label="Main">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item.to) }"
          :aria-current="isActive(item.to) ? 'page' : undefined"
          :aria-label="iconsOnly ? item.label : undefined"
          :title="iconsOnly ? item.label : undefined"
        >
          <span class="nav-icon" aria-hidden="true" v-html="item.icon"></span>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <button
        class="sidebar-toggle"
        type="button"
        :aria-expanded="!iconsOnly"
        :aria-label="iconsOnly ? 'Expand sidebar' : 'Collapse sidebar'"
        @click="toggleSidebar"
      >
        <!-- chevron icon; rotate with CSS when collapsed -->
      </button>
    </aside>

    <!-- Backdrop only exists while the small-screen overlay is open -->
    <div v-if="overlayOpen" class="sidebar-backdrop" @click="overlayOpen = false"></div>

    <div class="main">
      <header class="topbar">
        <div class="topbar-start"><!-- global filters --></div>
        <div class="topbar-end"><!-- locale switcher, user menu --></div>
      </header>
      <main class="main-content"><router-view /></main>
    </div>
  </div>
</template>
```

`v-html` with **static, author-written SVG strings** is fine. Never use it with user or API data. As an alternative, render icons through a small `<NavIcon :name>` component with a `switch` over inline `<svg>` blocks.

If the app's active-state logic is `$route.path === '/x'`, keep exact matching for `/` (otherwise Overview is always active) and use prefix matching for others only if the app already did.

## State logic

```js
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'

const STORAGE_KEY = 'sidebar-collapsed'
const SMALL_QUERY = '(max-width: 1023px)'

const route = useRoute()
const collapsed = ref(localStorage.getItem(STORAGE_KEY) === 'true')   // wide-screen preference
const overlayOpen = ref(false)                                         // small-screen overlay
const isSmallScreen = ref(false)

// Small screens are icons-only by default and ignore the saved desktop preference,
// so a sidebar expanded on a laptop does not eat a tablet screen. Expanding there
// opens a temporary overlay instead of changing the preference.
const iconsOnly = computed(() => (isSmallScreen.value ? !overlayOpen.value : collapsed.value))

const toggleSidebar = () => {
  if (isSmallScreen.value) {
    overlayOpen.value = !overlayOpen.value
  } else {
    collapsed.value = !collapsed.value
    localStorage.setItem(STORAGE_KEY, String(collapsed.value))
  }
}

let mql
const onMediaChange = (e) => {
  isSmallScreen.value = e.matches
  overlayOpen.value = false // never carry an open overlay across a breakpoint change
}
const onKeydown = (e) => { if (e.key === 'Escape') overlayOpen.value = false }

onMounted(() => {
  mql = window.matchMedia(SMALL_QUERY)
  isSmallScreen.value = mql.matches
  mql.addEventListener('change', onMediaChange)
  window.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => {
  mql?.removeEventListener('change', onMediaChange)
  window.removeEventListener('keydown', onKeydown)
})

// Navigating from the overlay should close it, like any mobile menu.
watch(() => route.fullPath, () => { overlayOpen.value = false })
```

When the component uses `export default { setup() { ... } }`, return `iconsOnly`, `overlayOpen`, `toggleSidebar`, `navItems` and `isActive` from `setup`.

## CSS

```css
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr); /* minmax(0) stops wide tables forcing overflow */
  min-height: 100vh;
  min-height: 100dvh; /* mobile browsers: 100vh includes the URL bar */
  transition: grid-template-columns var(--transition);
}
.app-shell.is-collapsed { grid-template-columns: var(--sidebar-collapsed-width) minmax(0, 1fr); }

/* Pin both columns explicitly. When the overlay makes the sidebar position:fixed it leaves
   the grid flow, and an auto-placed .main would slide into the 64px rail column. */
.main { grid-column: 2; min-width: 0; }

.sidebar {
  grid-column: 1;
  position: sticky; top: 0; height: 100vh; height: 100dvh;
  display: flex; flex-direction: column; gap: var(--space-2);
  padding: var(--space-4) var(--space-3);
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  overflow-y: auto; overflow-x: hidden;
  z-index: 200;
}

.nav-item {
  display: flex; align-items: center; gap: var(--space-3);
  height: 40px; padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted); text-decoration: none;
  font-size: var(--text-sm); font-weight: 500;
  white-space: nowrap;
  transition: background var(--transition), color var(--transition);
}
.nav-item:hover { background: var(--color-surface-hover); color: var(--color-text); }
.nav-item.active { background: var(--color-accent-soft); color: var(--color-accent); }
.nav-item:focus-visible, .sidebar-toggle:focus-visible {
  outline: 2px solid var(--color-accent); outline-offset: 2px;
}
.nav-icon { display: inline-flex; flex-shrink: 0; width: 20px; height: 20px; }

/* Icons-only: hide labels visually but keep them for screen readers */
.is-collapsed .nav-label, .is-collapsed .brand-text {
  position: absolute; width: 1px; height: 1px; overflow: hidden;
  clip: rect(0 0 0 0); white-space: nowrap;
}
.is-collapsed .nav-item { justify-content: center; padding: 0; }

.sidebar-toggle { margin-top: auto; }

.topbar {
  position: sticky; top: 0; z-index: 100;
  display: flex; align-items: center; justify-content: space-between; gap: var(--space-4);
  min-height: var(--topbar-height);
  padding: var(--space-2) var(--space-8);
  /* Solid surface on purpose: backdrop-filter (frosted glass) makes the topbar a containing
     block for positioned descendants, which can clip or mis-position dropdown menus inside it. */
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.topbar-start { flex: 1; min-width: 0; }
.topbar-end { display: flex; align-items: center; gap: var(--space-3); }

.main-content {
  width: 100%; max-width: var(--content-max-width);
  margin: 0 auto; padding: var(--space-8);
}

/* Small screens: the grid column stays at the rail width; the overlay floats above */
@media (max-width: 1023px) {
  .app-shell, .app-shell.is-collapsed { grid-template-columns: var(--sidebar-collapsed-width) minmax(0, 1fr); }
  .app-shell.is-overlay .sidebar {
    position: fixed; left: 0; top: 0; bottom: 0;
    width: var(--sidebar-width);
    box-shadow: var(--shadow-lg);
  }
  .sidebar-backdrop {
    position: fixed; inset: 0; z-index: 150;
    background: rgba(15, 23, 42, 0.35);
  }
  .topbar { padding: var(--space-2) var(--space-4); flex-wrap: wrap; }
  .main-content { padding: var(--space-4); }
}
```

## Top bar with global filters

```css
/* Below 1280px: controls stay on row 1 (right-aligned); filters take a full-width row 2 */
@media (max-width: 1279px) {
  .topbar { flex-wrap: wrap; row-gap: var(--space-3); }
  .topbar-start { order: 2; flex-basis: 100%; }
  .topbar-end { margin-left: auto; }
}
/* Phones: a two-row sticky bar would cover too much of the screen */
@media (max-width: 639px) {
  .topbar { position: static; }
}
```

In the filter component, at the same 1279px breakpoint, use `display: grid; grid-template-columns: repeat(N, minmax(0, 1fr))` with the label stacked above a `width: 100%` select. Use 2 columns below 640px.

In the user-menu and locale components, below 640px, hide the name or label with the visually-hidden pattern (`position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0)`) and hide the chevron. Keep the avatar and globe.

## Pitfalls
- **Sticky offsets tied to the old nav.** Anything with `top: 70px` (filter bars, table headers) floats in the wrong place once the top nav is gone. Remove the offset, or set it to `var(--topbar-height)` if the element is still meant to stick below the top bar.
- **Dropdowns in a new position.** Menus that open `top: 100%; right: 0` work in the top-right of the top bar, but open off-screen from a sidebar footer. Check every moved dropdown.
- **z-index layering.** Keep the order content < topbar (100) < backdrop (150) < sidebar (200) < modals (1000 and up). Existing modals often use 1000 to 2000; check them before picking numbers.
- **Grid auto-placement with a fixed overlay.** Once the sidebar becomes `position: fixed`, it no longer occupies grid column 1, so the main area moves left unless it's pinned with `grid-column: 2`.
- **Views overflow once the content area narrows.**
  - `repeat(2, 1fr)` can't shrink below its content. Use `minmax(0, 1fr)`.
  - `minmax(320px, 1fr)` forces 320px even on a 311px phone. Use `minmax(min(320px, 100%), 1fr)`.
  - Flex rows of chart bars need `min-width: 0` on the flex items, because their default `min-width: auto` is the label width.
  - Collapse two-column chart grids to one column below about 1280px.
- **Media query source order in scoped styles.** A `@media` block placed above the base rule it overrides loses, because both have the same specificity. Put each media block after its base rule.
- **Overflow from wide tables.** Without `minmax(0, 1fr)` on the main column, a wide table stretches the grid and causes horizontal page scroll. Keep tables scrolling inside their own `.table-container { overflow-x: auto }`.
- **`100vh` on mobile** includes the browser chrome. Use `100dvh` with a `100vh` fallback, as above.
- **Hover-only affordances.** Tooltips from `title` don't appear on touch screens. Icons must be recognisable on their own, so choose distinct, conventional icons.
