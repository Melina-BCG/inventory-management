# Design tokens

A small, light SaaS token set. Put it on `:root` in the global stylesheet: unscoped `<style>` in `App.vue`, or `src/style.css`.

## Mapping an existing palette
Start from the app's most-used hex values (see the audit step in SKILL.md) and assign each to a role.

| Role | How to pick it | Typical slate example |
|---|---|---|
| `--color-text` | Darkest frequent colour, used for headings | #0f172a |
| `--color-text-muted` | Mid grey, used for labels and secondary text | #64748b |
| `--color-text-subtle` | Lighter grey, used for placeholders and icons | #94a3b8 |
| `--color-border` | Most frequent very light grey | #e2e8f0 |
| `--color-border-strong` | Hover or emphasis border | #cbd5e1 |
| `--color-bg` | Page background | #f8fafc |
| `--color-surface` | Cards, sidebar and top bar | #ffffff |
| `--color-surface-hover` | Row or nav hover | #f1f5f9 |
| `--color-accent` | The existing primary blue or brand colour | #2563eb |
| `--color-accent-soft` | Tinted background for active nav | #eff6ff |

If the app has its own brand colour, it becomes `--color-accent`. Don't swap the brand for a "nicer" colour. A redesign that changes brand identity isn't what users mean by "make it professional".

**Contrast.** Body text against the background needs at least 4.5:1 (WCAG AA), and large text or icons at least 3:1.
- Slate-500 (#64748b) on white is about 4.8:1, which is fine for secondary text.
- Slate-400 (#94a3b8) is about 2.6:1, so use it only for decorative icons or placeholders, not for text people need to read.

## Default token block

```css
:root {
  /* Colour: derived from the app's existing palette (see mapping table) */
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

  /* Status: tinted background + dark text reads calmer than saturated fills */
  --color-success: #15803d;  --color-success-soft: #dcfce7;
  --color-info: #1d4ed8;     --color-info-soft: #dbeafe;
  --color-warning: #a16207;  --color-warning-soft: #fef9c3;
  --color-danger: #b91c1c;   --color-danger-soft: #fee2e2;

  /* Spacing: 4px base. Use these for every padding/margin/gap */
  --space-1: 0.25rem;  /* 4px */
  --space-2: 0.5rem;   /* 8px */
  --space-3: 0.75rem;  /* 12px */
  --space-4: 1rem;     /* 16px */
  --space-5: 1.25rem;  /* 20px */
  --space-6: 1.5rem;   /* 24px */
  --space-8: 2rem;     /* 32px */
  --space-10: 2.5rem;  /* 40px */

  /* Radius */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-full: 999px;

  /* Shadow: subtle; borders do most of the separation work */
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);
  --shadow-lg: 0 12px 32px rgba(15, 23, 42, 0.12);

  /* Typography */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 0.9375rem;
  --text-lg: 1.125rem;
  --text-xl: 1.5rem;
  --text-2xl: 1.75rem;

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-collapsed-width: 64px;
  --topbar-height: 60px;
  --content-max-width: 1440px;

  /* Motion */
  --transition: 150ms ease;
}

@media (prefers-reduced-motion: reduce) {
  :root { --transition: 0ms; }
}
```

## Applying tokens to shared classes (patterns)

```css
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  padding: var(--space-6);
  box-shadow: var(--shadow-sm);
}
.card-header { display: flex; align-items: center; justify-content: space-between;
  gap: var(--space-4); margin-bottom: var(--space-5); }
.card-title { font-size: var(--text-lg); font-weight: 600; color: var(--color-text); }

.stats-grid { display: grid; gap: var(--space-5);
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); margin-bottom: var(--space-6); }

th { font-size: var(--text-xs); font-weight: 600; text-transform: uppercase;
  letter-spacing: 0.04em; color: var(--color-text-muted); padding: var(--space-3) var(--space-4); }
td { padding: var(--space-3) var(--space-4); border-top: 1px solid var(--color-border); }
tbody tr:hover { background: var(--color-surface-hover); }

.badge { display: inline-flex; align-items: center; padding: 2px var(--space-2);
  border-radius: var(--radius-full); font-size: var(--text-xs); font-weight: 600; }
.badge.success { background: var(--color-success-soft); color: var(--color-success); }
```

Keep any status-variant class names the app already uses, such as `.badge.increasing` or `.stat-card.warning`. Map them onto the status tokens rather than deleting them.
