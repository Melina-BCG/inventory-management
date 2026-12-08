---
name: vue-saas-redesign
description: Redesign a Vue 3 app's UI into a modern, professional SaaS-style interface. It replaces a top nav bar with a collapsible left sidebar (icons-only on smaller screens), adds a design-token system (CSS variables for colour, spacing, radii, shadows, type) and restyles shared cards, tables, badges and page headers for consistent spacing. Use this skill whenever the user wants to redesign, modernize, refresh or "make professional" the look of a Vue 3 / Vite app. Also use it when they ask for a sidebar or vertical nav instead of a top nav, a SaaS or dashboard aesthetic, cleaner card layouts, or consistent spacing, even if they don't say "redesign". Not for building new features or for non-Vue frameworks.
---

# Vue 3 SaaS Redesign

Turn an existing Vue 3 app into a polished SaaS-style interface without changing how it behaves. The result has:
- a left sidebar that collapses to icons-only;
- a slim sticky top bar;
- a token-driven design system;
- shared component styles with consistent spacing.

The guiding idea: **change how things look, not what they do.** Users of the app should find every page, control and filter exactly where the logic expects it, just presented better. That constraint keeps the diff reviewable and keeps existing tests meaningful.

## Workflow

### 1. Audit before touching anything
Read enough to answer these before writing code, because the answers decide where every change goes:

- **Shell and routing.** Find the entry point (`main.js` or `main.ts`), the router config and the app shell: usually `App.vue`, sometimes `layouts/`. List every nav item and its route.
- **Global chrome.** List what sits in the current header: brand, nav links, user menu, locale switcher, global filters, notifications. Every item needs a new home. Dropping one silently is the most common regression.
- **Styling approach.** Are global styles in `App.vue`, `style.css` or `main.css`? Is there a UI framework (Tailwind, Vuetify, PrimeVue, Element Plus) or an icon library?
  - If there is one, build with its primitives and tokens instead of hand-written CSS. Two styling systems fighting each other is worse than either alone.
- **Palette.** Count the hex colours across `.vue` and `.css` files:

  ```bash
  grep -rhoE '#[0-9a-fA-F]{6}' src | sort | uniq -c | sort -rn | head -20
  ```

  The top results are the app's de facto palette. Derive tokens from them rather than inventing a new brand.
- **Shared classes.** Find which class names views share, such as `.card`, `.stat-card`, `.page-header`, `.badge` and table styles. Restyling these definitions upgrades every view at once.
- **Coupling.** Look for anything that assumes the old layout:
  - sticky offsets like `top: 70px`;
  - dropdowns positioned `top: 100%; right: 0`;
  - fixed heights such as `calc(100vh - 70px)`;
  - z-index values;
  - **view layouts that assumed full-width content.** The sidebar takes 240px from every page, so grids with plain `1fr` or `minmax(320px, 1fr)` tracks, and flex rows of bars or cards, start overflowing at 1024px and on phones. Find them up front:

    ```bash
    grep -rn "grid-template-columns" src | grep -v "minmax(0"
    ```
- **Project conventions.** Read CLAUDE.md and any agent or skill rules. Examples: "delegate .vue edits to a subagent", "no emojis", design colours, i18n requirements. Follow them; they override this skill's defaults.

### 2. Introduce design tokens
Add CSS custom properties on `:root` in the global stylesheet. See [references/design-tokens.md](references/design-tokens.md) for the default set, how to map existing hex values onto tokens, and the contrast check.

Tokens are what make spacing "consistent". Once the padding on cards, gaps in grids and spacing in headers all come from one 4px-based scale, the UI looks deliberate. Keep the set small, since a token nobody uses is noise.

### 3. Build the app shell
Use a CSS grid with two columns, `sidebar | main`. See [references/app-shell.md](references/app-shell.md) for the template, state logic and CSS.

- **Sidebar:**
  - brand at the top;
  - nav links, each with an icon and a label;
  - a collapse/expand toggle at the bottom.
- **Main area:**
  - a sticky top bar holding global filters on the left and the user and locale controls on the right;
  - then a centred content container with a max-width and token padding.
- **Preserve every route path, i18n key and active-state rule.** Use `router-link`'s active classes or `$route` checks the way the app already does.
- **Put dropdown-owning controls where their dropdowns already work.** A user menu that opens downward and right-aligned keeps working in the top-right of the top bar. Moving it to the sidebar footer would need the dropdown repositioned, which is extra risk for no user benefit. Only do it if asked.

### 4. Responsive behaviour and accessibility
The sidebar has two widths: expanded (about 240px, icon and label) and icons-only (about 64px).

| Screen | Default | Toggle |
|---|---|---|
| 1024px and up | Expanded | Collapse button switches to icons-only. The preference is saved in `localStorage`. |
| Below 1024px | Icons-only, automatically | Expand opens the full sidebar as an **overlay** with a backdrop, so the content doesn't reflow. It closes on backdrop click, Escape or route change. |

Small screens ignore the saved desktop preference on purpose: a 240px sidebar would eat most of a tablet screen. Icons-only keeps navigation one tap away, with no hidden hamburger menu.

The top bar needs its own breakpoints when it holds global filters. Measure the filters' inline width against the top bar at 1024px rather than guessing:
- **Below about 1280px**, if the filters no longer fit beside the user and locale controls, move them to a full-width second row and lay them out as an even grid with each label above its select. Free `flex-wrap` leaves ragged rows.
- **Below about 640px**, reduce the user and locale buttons to avatar and icon, hiding the text visually rather than removing it so the buttons keep their accessible names. If the top bar is still taller than about 120px, make it non-sticky so it doesn't cover a fifth of the screen.

See [references/app-shell.md](references/app-shell.md) for the CSS.

Accessibility comes with the redesign, not after it:
- `<nav aria-label="Main">`, and `aria-current="page"` on the active link.
- In icons-only mode, labels are visually hidden, not removed, and each link gets an `aria-label` and a `title` tooltip.
- The toggle has `aria-expanded` and an `aria-label` that says what it will do.
- Show visible `:focus-visible` rings, and use `prefers-reduced-motion` to disable transitions.

### 5. Restyle shared component classes
Rewrite the **definitions** of the shared classes using tokens: cards, card headers and titles, stat cards and grids, tables, badges and status colours, buttons, inputs and selects, page headers, loading and error states.

Keep the **class names**, because views already use them. Renaming classes forces edits in every view and turns a styling change into a markup refactor.

What a "polished SaaS look" means in practice:
- One border colour, one radius scale, and subtle shadows used sparingly.
- Generous, consistent padding.
- Muted secondary text, and a single accent colour for interactive or active states.
- Tables with quiet headers (small, uppercase or medium weight, muted) and comfortable row height.
- Status colours kept to green, blue, amber and red, as tinted backgrounds with dark text rather than saturated fills.
- Small robustness rules that matter once content is narrower:
  - badges get `white-space: nowrap`, since a pill split over two lines reads as two badges;
  - card headers get `flex-wrap: wrap`, so header actions like search boxes drop below the title;
  - the brand subtitle gets `text-overflow: ellipsis`.

### 6. Icons
Use inline SVG icons: 20px, `stroke="currentColor"`, `fill="none"`, `stroke-width` 1.75 to 2, so they inherit hover and active colours. Simple line icons in the Lucide or Feather style are fine to write inline.
- Don't add an icon package unless the app already uses one.
- Never use emojis as icons. They render inconsistently across platforms and look unprofessional.

### 7. Verify
- Build: `npm run build`, or the project's equivalent.
- Run the app and visit every route:
  - each one renders;
  - the active nav item is correct;
  - there are no console errors;
  - filters and menus still work.
- Check three widths: 1440, 1024 and 375px. Don't rely on screenshots alone to find horizontal overflow, because overflowing text doesn't show in element boxes. Run the overflow check in [references/verify.md](references/verify.md) on every route at each width.
  - At 1440 and 1024, the collapse toggle works and persists across a reload.
  - At 375, there's no horizontal scroll, the sidebar is icons-only and the overlay opens and closes.
- If Playwright or another browser tool is available, take screenshots at each width and look at them. If you can't run the app (sandbox, missing dependencies), say so plainly and give the user a short manual checklist instead.

### 8. Report
Tell the user:
- the files changed, each with a one-line why;
- where each piece of the old header went;
- anything still using hardcoded colours or spacing, typically view-scoped styles left alone to keep scope tight;
- suggested follow-ups.

## Guardrails
- **No behaviour changes.** Don't change script logic, API calls, props or emitted events. The exception is the small amount of new UI state the shell needs: collapse, overlay and media query.
- **No new dependencies** unless the user asks. A redesign shouldn't drag in Tailwind or an icon pack.
- **Scope.** By default restyle the shell and shared classes only. Sweep individual views and modals only if the user asks for that.
  - The exception is layout breakage the new shell causes in a view, such as overflow from the narrower content area. Fix it there with the smallest CSS change, like `minmax(0, 1fr)`, `min(320px, 100%)` or `min-width: 0`, plus a comment. Leaving it broken isn't "keeping scope tight".
- **Keep the existing tests passing.** Don't commit; leave that to the user.
- **Comment non-obvious layout logic.** Examples: why small screens ignore the saved preference, or why a sticky offset was removed. The next person will otherwise "fix" it back.
