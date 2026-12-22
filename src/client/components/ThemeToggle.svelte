<script lang="ts">
  /**
   * Light/dark toggle shared by every layout (public, auth, admin console).
   *
   * Stateless on purpose: the boot script in inertia.ts has already set
   * <html data-theme> before first paint, so the icon is pure CSS — the
   * moon shows in light mode, the sun in dark mode via the `dark:` variant.
   * No $state to sync, no hydration mismatch, no inline-style writes
   * (CSP `style-src` without unsafe-hashes blocks `el.style.*`).
   */
  let {
    label = 'Toggle theme',
    class: className = 'inline-flex items-center justify-center w-10 h-10 border border-gh-line rounded-lg bg-gh-panel text-gh-ink cursor-pointer shrink-0 transition-colors hover:bg-gh-gold-soft hover:no-underline',
  }: { label?: string; class?: string } = $props()

  function toggle() {
    const el = document.documentElement
    const current =
      el.getAttribute('data-theme') === 'dark' ||
      (!el.getAttribute('data-theme') &&
        typeof matchMedia !== 'undefined' &&
        matchMedia('(prefers-color-scheme: dark)').matches)
        ? 'dark'
        : 'light'
    const next = current === 'dark' ? 'light' : 'dark'
    el.setAttribute('data-theme', next)
    try {
      localStorage.setItem('theme', next)
    } catch {
      /* ignore (private mode / SSR) */
    }
  }
</script>

<button type="button" class={className} aria-label={label} title={label} onclick={toggle}>
  <!-- Shown in light mode: click to go dark. -->
  <svg
    class="dark:hidden"
    viewBox="0 0 24 24"
    width="18"
    height="18"
    fill="none"
    stroke="currentColor"
    stroke-width="2"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" />
  </svg>
  <!-- Shown in dark mode: click to go light. -->
  <svg
    class="hidden dark:block"
    viewBox="0 0 24 24"
    width="18"
    height="18"
    fill="none"
    stroke="currentColor"
    stroke-width="2"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <circle cx="12" cy="12" r="4" />
    <path
      d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"
    />
  </svg>
</button>
