---
name: saas-ui-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface - a vertical navigation sidebar on the left (replacing a top nav bar), a slim top utility bar, a consistent spacing and design-token system, and polished cards, tables, and controls. Use when the user asks to modernize, restyle, or "make professional" a Vue 3 app's layout, move navigation into a sidebar, or apply consistent spacing across views.
---

# SaaS UI Redesign for Vue 3

Turn a Vue 3 app with a top navigation bar into a SaaS-style layout: a fixed left sidebar, a slim top bar, and a content area built on shared design tokens. The goal is a visual and structural redesign, not a functional one. Every route, filter, modal, and data binding must work exactly as before.

## Ground rules

- **Keep behavior unchanged.** Don't change API calls, props, emits, store or composable logic, or route paths. Only markup structure, CSS, and layout-only state such as whether the sidebar is collapsed.
- **Follow the project's conventions.** Read the root and `client/` `CLAUDE.md` first. If they say `.vue` edits must go through a specific subagent (for example `vue-expert`), delegate those edits to it and give it this skill's spec.
- **Match the existing code style.** If components use the Options API, stay with it. If they use `<script setup>`, use that.
- **No new dependencies** (UI kits, icon packs, CSS frameworks) unless the user asks for them. Use plain CSS and inline SVG icons.
- **No emojis in the UI.** Use inline SVG icons: 20px, `stroke="currentColor"`, `stroke-width="1.75"`, `fill="none"`, `aria-hidden="true"`.
- **Keep i18n intact.** If labels come from `t('...')` or a similar helper, keep using it. Never replace translated labels with hardcoded strings. If you add a new label, add it to every locale file.
- **Keep the existing palette** unless the user asks for a new one. Turn it into tokens rather than inventing colors.

## Workflow

### 1. Audit (read-only)

Find and note:
- The layout shell: usually `App.vue` or `layouts/*.vue`. Find where the top nav, `<router-view>`, and global UI (filters, language switcher, profile menu, notifications) are rendered.
- Every nav item and its route: compare `router` definitions with the nav links. Report routes that exist but aren't linked.
- Where global styles live (`App.vue` `<style>`, `main.css`, `style.css`) and any existing colors, font stacks, and spacing values.
- Repeated UI patterns across views: page headers, stat/KPI cards, tables, badges, buttons, modals, empty and loading states.
- Hardcoded spacing values that are off a 4px grid (for example 13px, 18px, 22px). Count them so you can report the cleanup.

### 2. Propose the plan and confirm

Before editing, show the user a short plan:
- Sidebar contents: brand, nav items with their icons, and optional grouping (for example "Overview" and "Operations").
- What moves to the top bar: page title, global filters, language switcher, profile menu.
- Which files will change.
- Any open questions, such as whether the sidebar should collapse or whether to add the unlinked routes.

Wait for approval unless the user already said to go ahead.

### 3. Add design tokens

Add CSS custom properties to `:root` in the global stylesheet. Use the project's existing colors. Defaults below follow a slate palette:

```css
:root {
  /* Spacing: 4px grid. Use only these values for padding, margin, and gap. */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-5: 20px; --space-6: 24px; --space-8: 32px; --space-10: 40px; --space-12: 48px;

  /* Radius and elevation */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgb(15 23 42 / 0.06);
  --shadow-md: 0 4px 12px rgb(15 23 42 / 0.08);

  /* Color */
  --color-bg: #f8fafc;            /* app background */
  --color-surface: #ffffff;       /* cards, sidebar, top bar */
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
  --color-success: #16a34a; --color-warning: #d97706; --color-danger: #dc2626;

  /* Typography */
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --text-xs: 12px; --text-sm: 13px; --text-base: 14px; --text-lg: 16px; --text-xl: 20px; --text-2xl: 24px;

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 72px;
  --topbar-height: 64px;
  --content-max-width: 1440px;
}
```

From here on, every spacing, radius, shadow, and color value in touched CSS must use a token.

### 4. Build the layout shell

Structure (adapt names to the project):

```html
<div class="app-shell" :class="{ 'sidebar-collapsed': collapsed, 'sidebar-open': mobileOpen }">
  <aside class="sidebar" aria-label="Main navigation">
    <div class="sidebar-brand"><!-- logo mark + product name --></div>
    <nav class="sidebar-nav">
      <div class="nav-section-label">Overview</div>
      <router-link to="/" class="nav-item" exact-active-class="is-active">
        <svg class="nav-icon" ...></svg>
        <span class="nav-label">{{ t('nav.dashboard') }}</span>
      </router-link>
      <!-- remaining items -->
    </nav>
    <div class="sidebar-footer"><!-- collapse toggle, optional user summary --></div>
  </aside>

  <div class="sidebar-backdrop" @click="mobileOpen = false"></div>

  <div class="main-area">
    <header class="topbar">
      <button class="menu-toggle" aria-label="Open navigation" @click="mobileOpen = true">...</button>
      <h1 class="page-title">{{ currentPageTitle }}</h1>
      <div class="topbar-actions"><!-- LanguageSwitcher, ProfileMenu --></div>
    </header>
    <!-- global filter bar, if the app has one, sits here under the top bar -->
    <main class="content"><router-view /></main>
  </div>
</div>
```

Behavior and styling requirements:
- **Sidebar:** `position: fixed`, full height, `width: var(--sidebar-width)`, surface background, right border, its own scroll when the nav overflows.
- **Main area:** `margin-left: var(--sidebar-width)`, with a transition when the sidebar collapses.
- **Nav items:** 40px tall, `gap: var(--space-3)`, `padding: 0 var(--space-3)`, `radius-md`. On hover, a subtle background. When active, the primary-soft background and primary text, plus `aria-current="page"`. Use `exact-active-class` for `/` so the Dashboard isn't highlighted on every route; use `active-class` for the others.
- **Collapsed mode (optional, desktop):** width becomes `--sidebar-width-collapsed`. Hide labels and show a `title` tooltip on each item. Save the state in `localStorage`.
- **Top bar:** sticky, `height: var(--topbar-height)`, surface background, bottom border. Show the current page title, derived from the route (`route.meta.title` or a path-to-i18n-key map), on the left and actions on the right.
- **Content:** `padding: var(--space-8)`, `max-width: var(--content-max-width)`.
- **Responsive:** below 1024px, the sidebar becomes an off-canvas drawer with `transform: translateX(-100%)`, shown when `.sidebar-open` is set. Add a backdrop, show the menu toggle, set `margin-left: 0`, and close the drawer when the route changes and when Escape is pressed.
- **Focus:** add a visible `:focus-visible` ring (2px primary outline, 2px offset) to all interactive elements.

### 5. Polish the views consistently

Apply the same patterns everywhere and fix spacing outliers as you go:
- **Page header:** title (`--text-2xl`, weight 600), muted subtitle, actions on the right; `margin-bottom: var(--space-6)`. If the top bar already shows the title, keep only the subtitle and actions here.
- **Cards:** surface background, 1px border, `radius-lg`, `shadow-sm`, `padding: var(--space-6)`. Grids use `gap: var(--space-6)`.
- **KPI cards:** small muted label, large value (`--text-2xl`, tabular numbers), optional trend line in status color.
- **Tables:** header row in `--text-xs` uppercase muted, row padding `var(--space-3) var(--space-4)`, row dividers only, hover background, numbers right-aligned with `font-variant-numeric: tabular-nums`.
- **Badges:** pill shape, soft status background with a strong status text color.
- **Buttons:** 36px tall. Primary is filled; secondary is surface with a border; ghost has no border. Use the same radius on all of them.
- **Forms and filters:** 36px controls, border color token, focus ring, labels in `--text-xs` muted.

Don't restyle charts' data colors unless they clash with the new palette.

### 6. Verify in the browser

With the dev servers running, use the project's browser testing tool (Playwright MCP if configured):
1. Visit every route. Confirm the active nav state, the page title, and that data loads.
2. Check for console errors and failed network requests, and compare them with the pre-redesign baseline.
3. Take screenshots at 1440, 1024, 768, and 375px widths. At 768 and 375, open and close the drawer.
4. Use Tab to move through the sidebar and check that focus rings show and the order is logical.
5. Exercise the global filters and one modal per view to confirm nothing broke.
6. If the app has multiple locales, switch locales and check that long labels don't overflow the sidebar.

### 7. Report

Summarize: the files changed, the new layout structure, the tokens added, the spacing outliers normalized (counts), any routes added to the nav, screenshots taken, and anything deliberately left out of scope.
