<template>
  <div :class="['app-shell', { 'is-collapsed': iconsOnly, 'is-overlay': overlayOpen }]">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">{{ t('nav.companyName').charAt(0) }}</span>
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
        :title="iconsOnly ? 'Expand sidebar' : 'Collapse sidebar'"
        @click="toggleSidebar"
      >
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <polyline points="15 18 9 12 15 6" />
        </svg>
      </button>
    </aside>

    <!-- Backdrop only exists while the small-screen overlay is open -->
    <div v-if="overlayOpen" class="sidebar-backdrop" @click="overlayOpen = false"></div>

    <div class="main">
      <header class="topbar">
        <div class="topbar-start">
          <FilterBar />
        </div>
        <div class="topbar-end">
          <LanguageSwitcher />
          <ProfileMenu
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
        </div>
      </header>
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

const STORAGE_KEY = 'sidebar-collapsed'
const SMALL_QUERY = '(max-width: 1023px)'

// Static, author-written SVG strings (safe for v-html; never put user/API data here).
// Lucide/Feather-style line icons: 20px, currentColor stroke so they follow hover/active colour.
const svg = (body) =>
  `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`

const ICONS = {
  // Overview: 2x2 dashboard grid
  overview: svg('<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'),
  // Inventory: package box
  inventory: svg('<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><polyline points="3 8 12 13 21 8"/><line x1="12" y1="13" x2="12" y2="21"/>'),
  // Orders: shopping cart
  orders: svg('<circle cx="9" cy="20" r="1"/><circle cx="18" cy="20" r="1"/><path d="M2 3h3l2.7 12.4a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 7H6"/>'),
  // Finance: banknote
  finance: svg('<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/>'),
  // Demand forecast: rising trend line
  demand: svg('<polyline points="3 17 9 11 13 15 21 7"/><polyline points="15 7 21 7 21 13"/>'),
  // Restocking: circular refresh arrows
  restocking: svg('<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><polyline points="3 21 3 16 8 16"/><polyline points="21 3 21 8 16 8"/>'),
  // Reports: document with text lines
  reports: svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/><line x1="9" y1="13" x2="15" y2="13"/><line x1="9" y1="17" x2="15" y2="17"/>')
}

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    // Nav order and routes are unchanged from the old top nav.
    const navItems = computed(() => [
      { to: '/', label: t('nav.overview'), icon: ICONS.overview },
      { to: '/inventory', label: t('nav.inventory'), icon: ICONS.inventory },
      { to: '/orders', label: t('nav.orders'), icon: ICONS.orders },
      { to: '/spending', label: t('nav.finance'), icon: ICONS.finance },
      { to: '/demand', label: t('nav.demandForecast'), icon: ICONS.demand },
      { to: '/restocking', label: t('nav.restocking'), icon: ICONS.restocking },
      { to: '/reports', label: t('nav.reports'), icon: ICONS.reports }
    ])

    // Exact path match, same as the old top nav (prefix matching would keep '/' always active).
    const isActive = (to) => route.path === to

    const collapsed = ref(localStorage.getItem(STORAGE_KEY) === 'true') // wide-screen preference
    const overlayOpen = ref(false) // small-screen overlay
    const isSmallScreen = ref(false)

    // Small screens are icons-only by default and ignore the saved desktop preference,
    // so a sidebar expanded on a laptop does not eat a tablet screen. Expanding there
    // opens a temporary overlay instead of changing the saved preference.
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
      // Never carry an open overlay across a breakpoint change
      overlayOpen.value = false
    }
    const onKeydown = (e) => {
      if (e.key === 'Escape') overlayOpen.value = false
    }

    // Navigating from the overlay should close it, like any mobile menu.
    watch(() => route.fullPath, () => { overlayOpen.value = false })

    onMounted(() => {
      loadTasks()
      mql = window.matchMedia(SMALL_QUERY)
      isSmallScreen.value = mql.matches
      mql.addEventListener('change', onMediaChange)
      window.addEventListener('keydown', onKeydown)
    })

    onBeforeUnmount(() => {
      mql?.removeEventListener('change', onMediaChange)
      window.removeEventListener('keydown', onKeydown)
    })

    return {
      t,
      navItems,
      isActive,
      iconsOnly,
      overlayOpen,
      toggleSidebar,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/* ---------- Design tokens ----------
   Derived from the app's existing slate palette; accent stays the existing #2563eb.
   Views inherit the new look by using these via the shared classes below. */
:root {
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-text-subtle: #94a3b8;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-hover: #f1f5f9;
  --color-accent: #2563eb;
  --color-accent-hover: #1d4ed8;
  --color-accent-soft: #eff6ff;

  /* Status: tinted background + dark text */
  --color-success: #15803d;  --color-success-soft: #dcfce7;
  --color-info: #1d4ed8;     --color-info-soft: #dbeafe;
  --color-warning: #a16207;  --color-warning-soft: #fef9c3;
  --color-danger: #b91c1c;   --color-danger-soft: #fee2e2;

  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;

  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-full: 999px;

  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);
  --shadow-lg: 0 12px 32px rgba(15, 23, 42, 0.12);

  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 0.9375rem;
  --text-lg: 1.125rem;
  --text-xl: 1.5rem;
  --text-2xl: 1.75rem;

  --sidebar-width: 240px;
  --sidebar-collapsed-width: 64px;
  --topbar-height: 60px;
  --content-max-width: 1440px;

  --transition: 150ms ease;
}

/* Disable motion for users who ask for it (transitions read this token) */
@media (prefers-reduced-motion: reduce) {
  :root { --transition: 0ms; }
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ---------- App shell ---------- */
.app-shell {
  display: grid;
  /* minmax(0, 1fr): without it a wide table stretches the column and the page scrolls sideways */
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  min-height: 100dvh; /* mobile browsers: 100vh includes the URL bar */
  transition: grid-template-columns var(--transition);
}

.app-shell.is-collapsed {
  grid-template-columns: var(--sidebar-collapsed-width) minmax(0, 1fr);
}

/* Explicit column: on small screens the overlay sidebar is position:fixed (out of grid flow),
   so without this the main area would auto-place into the 64px rail column. */
.main {
  grid-column: 2;
  min-width: 0;
}

/* z-index order: content < topbar (100) < backdrop (150) < sidebar (200) < dropdowns/modals (1000+).
   Existing modals use 1000-2000, so everything here stays below them. */
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  height: 100dvh;
  grid-column: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-3);
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  overflow-y: auto;
  overflow-x: hidden;
  z-index: 200;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-2);
  margin-bottom: var(--space-4);
}

.brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: #ffffff;
  font-weight: 700;
  font-size: var(--text-base);
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.2;
}

.brand-name {
  font-size: var(--text-base);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
  white-space: nowrap;
}

.brand-sub {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  /* The subtitle is wider than the 240px sidebar allows and was cut off hard at the border */
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: 500;
  white-space: nowrap;
  transition: background var(--transition), color var(--transition);
}

.nav-item:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.nav-item.active {
  background: var(--color-accent-soft);
  color: var(--color-accent);
}

.nav-item:focus-visible,
.sidebar-toggle:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

.nav-icon {
  display: inline-flex;
  flex-shrink: 0;
  width: 20px;
  height: 20px;
}

/* Icons-only: labels are hidden visually but kept in the DOM so screen readers still read them */
.is-collapsed .nav-label,
.is-collapsed .brand-text {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.is-collapsed .nav-item {
  justify-content: center;
  padding: 0;
}

.is-collapsed .sidebar-brand {
  justify-content: center;
  padding: 0;
}

.sidebar-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: auto; /* pins the toggle to the bottom of the sidebar */
  height: 40px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text-muted);
  cursor: pointer;
  transition: background var(--transition), color var(--transition);
}

.sidebar-toggle:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.sidebar-toggle svg {
  transition: transform var(--transition);
}

/* Chevron points right when the sidebar can be expanded */
.is-collapsed .sidebar-toggle svg {
  transform: rotate(180deg);
}

/* Top bar. Do NOT add overflow:hidden here: the language/profile dropdowns (z-index 1000)
   open downward from inside it and would be clipped. Also no backdrop-filter: it would
   make the bar a containing block for positioned descendants. */
.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  min-height: var(--topbar-height);
  padding: var(--space-2) var(--space-8);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.topbar-start {
  flex: 1;
  min-width: 0;
}

.topbar-end {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  flex-shrink: 0;
}

.main-content {
  width: 100%;
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--space-8);
}

/* Below 1280px the filters and the locale/profile controls cannot share one row. Put the
   controls on the first row (right-aligned, where their dropdowns already open correctly)
   and give the filters a full-width second row; FilterBar.vue lays them out as a grid. */
@media (max-width: 1279px) {
  .topbar {
    flex-wrap: wrap;
    row-gap: var(--space-3);
    padding-top: var(--space-3);
    padding-bottom: var(--space-3);
  }

  .topbar-start {
    order: 2;
    flex-basis: 100%;
  }

  .topbar-end {
    margin-left: auto;
  }
}

/* Small screens: the grid column stays at the rail width; the expanded sidebar floats above
   the content as an overlay so the page does not reflow. */
@media (max-width: 1023px) {
  .app-shell,
  .app-shell.is-collapsed {
    grid-template-columns: var(--sidebar-collapsed-width) minmax(0, 1fr);
  }

  .app-shell.is-overlay .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    bottom: 0;
    width: var(--sidebar-width);
    box-shadow: var(--shadow-lg);
  }

  .sidebar-backdrop {
    position: fixed;
    inset: 0;
    z-index: 150;
    background: rgba(15, 23, 42, 0.35);
  }

  .topbar {
    padding: var(--space-2) var(--space-4);
    flex-wrap: wrap;
  }

  .main-content {
    padding: var(--space-4);
  }
}

/* Phones: with the filters on two rows the topbar is ~170px tall; kept sticky it would cover a
   fifth of the screen, so it scrolls away with the page here. */
@media (max-width: 639px) {
  .topbar {
    position: static;
  }
}

/* ---------- Shared view classes (names unchanged; definitions use tokens) ---------- */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-5);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition: border-color var(--transition), box-shadow var(--transition);
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

/* Status variants colour only the value; card chrome stays neutral */
.stat-card.warning .stat-value { color: var(--color-warning); }
.stat-card.success .stat-value { color: var(--color-success); }
.stat-card.danger .stat-value { color: var(--color-danger); }
.stat-card.info .stat-value { color: var(--color-info); }

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-6);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  flex-wrap: wrap; /* header actions (search, buttons) drop below the title on narrow cards */
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-5);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

/* Wide tables scroll inside their container instead of stretching the page */
.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-border);
  color: var(--color-text);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color var(--transition);
}

tbody tr:hover {
  background: var(--color-surface-hover);
}

.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px var(--space-2);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
  /* A pill split over two lines ("LOW / STOCK") reads as two badges; narrow tables scroll instead */
  white-space: nowrap;
}

/* Semantic variants and trend/priority aliases map onto the four status tokens.
   Mapping: increasing/low -> green/blue as before; stable -> blue (was indigo, outside the
   green/blue/yellow/red status set); decreasing/high -> red; medium -> yellow. */
.badge.success,
.badge.increasing {
  background: var(--color-success-soft);
  color: var(--color-success);
}

.badge.warning,
.badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger);
}

.badge.info,
.badge.stable,
.badge.low {
  background: var(--color-info-soft);
  color: var(--color-info);
}

.loading {
  text-align: center;
  padding: var(--space-10);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger-soft);
  color: var(--color-danger);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
