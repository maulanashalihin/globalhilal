---
type: concept
slug: design-tokens
created: 2026-12-22
updated: 2026-12-22
---

# Design tokens

The single source of truth for GlobalHilal's visual tokens. **If a value here
and `src/client/styles.css` ever disagree, `styles.css` wins** — and the fix
belongs in this file in the same change. Read alongside
[[ui-design-principles]] and [[ui-anti-patterns]] before any UI work.

## How tokens flow

1. `src/client/styles.css` defines CSS custom properties, separately for
   `[data-theme="light"]` and `[data-theme="dark"]` on `<html>`.
2. `src/client/tailwind.css` bridges them into Tailwind utilities via
   `@theme inline` (utilities compile to `var(--token)`, so dark mode
   switches at runtime with no duplicated values).
3. Components use the *utility* names (`bg-gh-sky`, `text-gh-soft`,
   `border-gh-line`, `bg-surface`, …) — never raw hex, except the
   always-night surfaces listed under "Night surfaces" below.

To change a token: edit `styles.css`, check the bridge in `tailwind.css`
covers it, mirror the new value here, then re-screenshot light **and** dark.

## Base tokens (boilerplate shell: admin/auth chrome)

| Token | Utility | Light | Dark |
| --- | --- | --- | --- |
| `--bg` | `bg-bg` | `#f8f9f7` | `#0a1424` |
| `--surface` | `bg-surface` | `#ffffff` | `#111e33` |
| `--border` | `border-border` | `#dce1dc` | `#24344f` |
| `--text` | `text-text` | `#131a17` | `#e8ecf3` |
| `--muted` | `text-muted` | `#5a6a62` | `#9aa7b8` |
| `--primary` | `text-primary`, `bg-primary` | `#047857` | `#10b981` |
| `--primary-hover` | `bg-primary-hover` | `#065f46` | `#34d399` |
| `--primary-soft` | `bg-primary-soft` | `#e4f2ea` | `#06281f` |
| `--danger` | `text-danger` | `#dc2626` | `#f87171` |
| `--success` | `text-success` | `#16a34a` | `#4ade80` |
| `--radius` | (radius scale base) | `8px` | `8px` |
| `--shadow` | `shadow-card` | `0 1px 2px rgb(20 40 30/.07), 0 10px 28px -12px rgb(20 40 30/.18)` | `0 1px 2px rgb(0 0 0/.4), 0 8px 24px -8px rgb(0 0 0/.5)` |

## GlobalHilal tokens (public site: observatory palette)

| Token | Utility | Light | Dark |
| --- | --- | --- | --- |
| `--gh-sky` | `bg-gh-sky` | `#f8f9f7` | `#0a1424` |
| `--gh-ink` | `text-gh-ink` | `#101f19` | `#f0ebdd` |
| `--gh-ink-soft` | `text-gh-soft` | `#47594f` | `#aebccb` |
| `--gh-line` | `border-gh-line` | `#dce1dc` | `#24344f` |
| `--gh-panel` | `bg-gh-panel` | `#edf0ed` | `#101d32` |
| `--gh-gold` | `text-gh-gold`, `border-gh-gold`, … | `#47594f` (ink-soft!) | `#e3b93e` |
| `--gh-gold-soft` | `bg-gh-gold-soft` | `#e3e8e3` | `#2a2410` |
| `--gh-gold-bright` | `text-gh-gold-bright`, `border-gh-gold-bright`, … | `#c99700` | `#e3b93e` |
| `--gh-night` | `bg-gh-night` | `#0a1526` | `#060c16` |

Defaults that come from these: `body` is `bg-gh-sky text-gh-ink`;
`:focus-visible` outline is 2px `var(--primary)`; `html` background is
`var(--gh-sky)` (painted under `[data-theme]`, no FOUC).

### The gold rules (learned the hard way — do not re-litigate)

- **Text never uses gold in light mode.** `--gh-gold` *is* ink-soft in
  light. Any AA-dark gold (`#7a4d00`, `#7c5e00`, …) on light paper reads
  muddy olive-brown. Kickers, pill/badge text, small labels: ink tones.
- **Large graphics use `--gh-gold-bright`** (light `#c99700` deep mustard,
  dark `#e3b93e`): logo mark, crescent icons, big numerals (Methodology),
  nav-active underline, card start bars, link underlines
  (`decoration-gh-gold-bright`), pin/quote accents. Chunky shapes stay
  clearly visible on paper; it is never used for small text.
- **Dark mode gold is the brand color** (`#e3b93e`): text and graphics
  alike, on navy.
- Measured anchors (do not re-derive casually): ink on sky ≈ 15:1+
  both themes; ink-soft on sky ≈ 6.4:1 light / 9.5:1 dark;
  mustard `#c99700` on paper ≈ 2.5:1 — graphics only, by design.

### Night surfaces (always dark, both themes)

Hero bands (Home, Today panel) and the footer stay night in *both* themes:
`bg-gh-night`, text `#f2ede0`, secondary `#b9c4c9`, accents `#e3b93e`
(hardcoded hex is correct *only* here). Their full-width dividers are
**1px at 35% opacity** (`border-[#e3b93e]/35`) — full-opacity 2px gold
lines are glary, especially in dark mode. The Today panel has no gold
border at all (background contrast defines it); do not re-add rules
around it.

## Typography tokens

| Token | Utility | Stack |
| --- | --- | --- |
| `--font-display` | `font-display` | `"Avenir Next", "Segoe UI", system-ui, -apple-system, sans-serif` (public EN wordmark/headings) |
| `--font-arabic` | `font-arabic` | `"Scheherazade New", "Traditional Arabic", "Geeza Pro", "Noto Naskh Arabic", serif` |
| `--font-sans` | `font-sans` | `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` (base body) |

Scale in use (keep the steps close; big jumps read as unbalanced):

- Hero date (Home): `text-[2.6rem] md:text-[4.15rem]`, bold, tight,
  `tabular-nums`; moon beside it is 160px. Secondary-language month name
  under it: cream on night — **3rem** when Arabic (Scheherazade's small
  metrics need the bump to reach optical parity), `2rem` when Latin
  on Arabic pages (Today: 2.2rem / 1.7rem) — the two secondaries must
  stay visually comparable to each other, not just to the primary.
- Arabic display text is optically ~1.3× smaller than Latin at the same
  nominal size (thin strokes, small glyph body): bump Arabic primaries
  accordingly — Home hero `md:text-[4.6rem]`, Today date `3.05rem`,
  Calendar titles `1.35rem` — and give them `leading-[1.1]`, not the
  Latin `0.95`.
- Page H1s: ~`text-[1.9rem]`–`2rem` bold tight. Section H2: `1.4rem`.
- Lead/body: `1.05rem` with `leading-[1.75]`; secondary rows/notes
  `0.95rem` leading relaxed; small labels `0.72rem` bold uppercase
  tracking wide — but in light those labels take `--gh-gold` = ink-soft
  (see gold rules).
- Dates/numbers: always `tabular-nums`.
- Arabic: `[lang="ar"]` letter-spacing is force-normalised in
  `tailwind.css` (tracking breaks script joins — never re-enable it).
- The "other script" month name beside the title must sit at the
  **start edge**: wrap it in a flex row (`flex` + inner span with
  `lang`/`dir`). A bare `dir="rtl"` block floats to the far side
  (the floating `رجب` bug) — this pattern is fixed in Home, Today,
  Calendar; reuse it everywhere.

## Theme mechanism

- `[data-theme]` on `<html>`, set before first paint by the boot script
  in `src/server/inertia.ts`: `localStorage("theme")` wins, else
  `prefers-color-scheme`, else light. Never write `el.style.*` there or
  anywhere — the CSP (`style-src 'self'` + nonce, no unsafe-hashes)
  blocks inline styles (this caused 110 console errors from `Stars`).
- SPA cache keys: the client appends `?_spa=1&v=<bundle version>` to every
  XHR (seeded from the booted page in `app.ts` setup, refreshed on every
  success). The server strips both params from the canonical `page.url`
  and the 409 Location, 302s document loads carrying them
  (`stripSpaParam` in `cache.ts`, mounted in `app.ts`), and marks JSON
  cacheable only when `v` matches the current version (else `no-store`).
  Never let either param leak: HTML cached under the XHR key poisons
  later visits — they receive HTML instead of JSON and Inertia renders
  it in `#inertia-error-dialog` (dulak commits `a3d0aa6`/`bdaf281`).
- Toggle: `src/client/components/ThemeToggle.svelte`, present in **every**
  layout (public header desktop + mobile, auth corner, admin header).
  Stateless: icon is CSS (`dark:hidden` moon / `hidden dark:block` sun),
  click flips the attribute and persists. Labels are localised via
  `t.header.themeToggle` (public) — the toggle needs no other state.
- `dark:` variant = `[data-theme="dark"]` (`@custom-variant` in
  `tailwind.css`). Prefer token-driven color switching over `dark:`
  overrides; reserve `dark:` for one-offs (e.g. wordmark gold in dark).

## Standard card recipe

Every standalone content card uses exactly this shape:

```
border-s-4 border-gh-gold-bright bg-surface shadow-sm rounded-e-md p-6
```

(mustard start bar, white surface, soft shadow, square start corners /
rounded end corners, 24px padding; alerts use `px-4 py-3`, the auth
panel uses `shadow-card p-8` with the same border recipe).
Applied: Home aside, Sources aside, provisional-warning boxes,
Dashboard, Profile, AdminReports, AdminHijriDetail, sidebar mini-card,
auth panel. **Exempt:** Calendar grid cells (a `gap-px` table, not
cards), badges/pills (components), the night hero panel.

Related surface rules:

- Page background is `bg-gh-sky`; standalone cards on it are `bg-surface`
  so they read as surfaces. Never put `bg-gh-sky` controls/cards on a
  `bg-gh-sky` page (they vanish) — form controls on the page are
  `bg-surface`; controls *inside* a surface card may be `bg-gh-sky`
  (inset look, e.g. auth inputs).
- Table header rows: `bg-gh-panel`.
- Header (public + admin): `bg-surface/95 backdrop-blur border-b
  border-gh-line`; nav inactive `text-gh-soft font-medium`, active
  ink bold + inset underline `var(--gh-gold-bright)`; language pill
  container `bg-gh-panel`, active segment `bg-surface shadow-sm` ink bold.

## Logo & wordmark

Assets in `public/brand/` (served at `/brand/*` via `servePublicFile`
in `app.ts` — pass the full `public/`-relative path — and embedded in
AOT builds via the explicit list in `scripts/compile.ts`; update both
when adding files):

| File | Use |
| --- | --- |
| `logo-mustard.png` | Mark in light mode (`#c99700`, transparent) |
| `logo-dark.png` | Mark in dark mode and footer (`#e3b93e`, transparent) |
| `favicon.png` | Favicon / app tile (gold G on `#0a1526`) |

The mark is the generated PNG "C" (bold G whose body is a crescent),
keyed transparent and recoloured flat — do not regenerate casually; a
replacement must be re-keyed/recoloured to these exact values.

Wordmark lockup (`Brand.svelte`, reused in header/auth/sidebar):

- Mark 28px (`dark:hidden` mustard / `hidden dark:block` gold — CSS only).
- "Global" **medium** ink + "Hilal" **bold** — ink in light,
  `dark:text-gh-gold` in dark. Never gold text in light.
- The lockup is one Latin unit in both locales: the container is
  `dir="ltr"` so its internal order is always mark → wordmark, while
  the unit itself anchors at the inline start (right edge in RTL).
  Letting RTL flex mirror the inside puts the G after the wordmark,
  which reads wrong. The G letterform is **never mirrored**. The
  wordmark spans are locked to `font-display` so the Latin name never
  inherits `font-arabic` on Arabic pages (which made it render in a
  serif face). Do not translate the wordmark.
- Footer (always night): mark `logo-dark.png` 24px, "Global" medium
  `#f2ede0`, "Hilal" bold `#e3b93e`.

## Moon-phase imagery (`Crescent.svelte`)

- Heroes (Home, Today): full disc + shadow via mask, faint-disc opacity
  0.3, **no `<title>`** (native tooltip on hover is a nuisance;
  `aria-label` carries the accessible name).
- Calendar cells & MonthDetail header: `bare` prop (no faint disc),
  day 6 early-waxing crescent, mustard via parent `text-gh-gold-bright`.
  Shown for every month that has *begun* (`start_gregorian` present,
  incl. the current month); future months get a dashed `gh-soft` circle.
  Never use day 29/30 phases as icons — a near-new moon renders as a
  pale empty plate.

## Motion

Only two keyframes in `styles.css`: `menu-in`, `fade-in`
(`animate-[menu-in_120ms_ease]` pattern). Starfield twinkle is SMIL
(`<animate>` in `Stars.svelte`), never inline `style=` (CSP).
`prefers-reduced-motion` kill-switch lives at the end of `styles.css`.

## Before changing any of this

1. Edit `styles.css` (+ `tailwind.css` bridge if adding a token).
2. Mirror the values in this file, same change.
3. Screenshot **both themes** (and Arabic RTL for layout-affecting
   changes) — a token change that looks right in one theme has broken
   the other before.
4. `bun run typecheck` and `bun run test` (`bun test --isolate`).

## Related

- [[ui-design-principles]] — how to approach UI work generally
- [[ui-anti-patterns]] — the AI tells to avoid (incl. beige, ghost cards)
- [[tailwind-v4-setup]] — Tailwind v4 mechanics in this repo
