<script lang="ts">
  import { Link, usePage } from '@inertiajs/svelte'
  import type { Snippet } from 'svelte'
  import Brand from './Brand.svelte'
  import ThemeToggle from './ThemeToggle.svelte'
  import { dict, switchLocalePath, withLocale } from '../i18n'
  import type { Locale, SharedPageProps } from '../../shared/types'

  let { children }: { children: Snippet } = $props()

  const page = usePage<SharedPageProps>()
  const url = $derived(page.url)
  const currentPath = $derived(url?.split('?')[0] ?? '')

  const locale = $derived((page.props.locale ?? 'en') as Locale)
  const t = $derived(dict(locale))
  const isAr = $derived(locale === 'ar')

  const NAV = $derived([
    { path: '/today', label: t.nav.today },
    { path: '/calendar', label: t.nav.calendar },
    { path: '/contribute', label: t.nav.contribute },
    { path: '/methodology', label: t.nav.methodology },
    { path: '/sources', label: t.nav.sources },
    { path: '/docs', label: t.nav.docs },
  ])

  const isActive = (path: string) =>
    path === '/today'
      ? currentPath === withLocale(locale, '/') || currentPath === withLocale(locale, '/today')
      : currentPath.startsWith(withLocale(locale, path))

  let menuOpen = $state(false)
  let headerRef = $state<HTMLElement | null>(null)

  // Close the mobile menu on every navigation.
  $effect(() => {
    url // track
    menuOpen = false
  })

  // Close on outside click / Escape (same pattern as Layout.svelte).
  $effect(() => {
    if (!menuOpen) return
    const onDown = (e: MouseEvent) => {
      if (headerRef && !headerRef.contains(e.target as Node)) menuOpen = false
    }
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && (menuOpen = false)
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  })
</script>

{#snippet langSwitch()}
  <!-- Plain anchors on purpose: a language switch must be a FULL document
       load. <html lang/dir> (and title/meta) are only rendered server-side
       per locale; an Inertia XHR swap updates the props but leaves
       dir="ltr" stuck on the Arabic page until a manual reload. -->
  <a
    href={switchLocalePath(url ?? '/', 'en')}
    class={`px-2.5 py-1 rounded-full transition-colors hover:no-underline ${locale === 'en' ? 'bg-surface text-gh-ink font-bold shadow-sm' : 'text-gh-soft hover:text-gh-ink'}`}
    aria-current={locale === 'en' ? 'page' : undefined}
  >
    English
  </a>
  <a
    href={switchLocalePath(url ?? '/', 'ar')}
    class={`px-2.5 py-1 rounded-full transition-colors hover:no-underline ${locale === 'ar' ? 'bg-surface text-gh-ink font-bold shadow-sm' : 'text-gh-soft hover:text-gh-ink'}`}
    aria-current={locale === 'ar' ? 'page' : undefined}
  >
    العربية
  </a>
{/snippet}

<div
  class={`min-h-screen bg-gh-sky text-gh-ink flex flex-col antialiased overflow-x-clip ${isAr ? 'font-arabic' : 'font-display'}`}
>
  <header bind:this={headerRef} class="sticky top-0 z-30 border-b border-gh-line bg-surface/95 backdrop-blur">
    <div class="w-full max-w-[1120px] mx-auto px-4 md:px-6 py-3.5 flex items-center gap-3">
      <Brand href={withLocale(locale, '/')} class="text-[1.15rem]" />
      <nav class="hidden md:flex items-center gap-1.5 ms-6" aria-label={t.nav.aria}>
        {#each NAV as item (item.path)}
          {@const active = isActive(item.path)}
          <Link
            href={withLocale(locale, item.path)}
            class={`px-3 py-2 text-[0.95rem] font-medium transition-colors hover:no-underline hover:text-gh-ink ${active ? 'text-gh-ink font-bold shadow-[inset_0_-2px_0_0_var(--gh-gold-bright)]' : 'text-gh-soft'}`}
            aria-current={active ? 'page' : undefined}
          >
            {item.label}
          </Link>
        {/each}
      </nav>
      <div class="ms-auto hidden md:flex items-center gap-2 text-sm">
        <div class="flex items-center gap-0.5 border border-gh-line rounded-full p-0.5 bg-gh-panel" aria-label={t.header.language}>
          {@render langSwitch()}
        </div>
        <ThemeToggle label={t.header.themeToggle} />
      </div>
      <div class="ms-auto md:hidden flex items-center gap-2">
        <ThemeToggle label={t.header.themeToggle} />
        <button
          type="button"
          class="inline-flex items-center justify-center w-10 h-10 border border-gh-line rounded-lg bg-transparent text-gh-ink cursor-pointer transition-colors hover:bg-gh-panel"
          aria-label={menuOpen ? t.nav.close : t.nav.menu}
          aria-expanded={menuOpen}
          aria-controls="public-nav"
          onclick={() => (menuOpen = !menuOpen)}
        >
          {#if menuOpen}
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M18 6 6 18M6 6l12 12" />
            </svg>
          {:else}
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M3 6h18M3 12h18M3 18h18" />
            </svg>
          {/if}
        </button>
      </div>
    </div>
    {#if menuOpen}
      <div class="md:hidden border-t border-gh-line animate-[menu-in_120ms_ease]">
        <nav id="public-nav" aria-label={t.nav.aria} class="w-full max-w-[1120px] mx-auto px-4 py-2">
          <ul class="m-0 p-0 list-none flex flex-col">
            {#each NAV as item (item.path)}
              {@const active = isActive(item.path)}
              <li>
                <Link
                  href={withLocale(locale, item.path)}
                  class={`flex items-center px-3 py-3 rounded-md text-[0.95rem] transition-colors hover:no-underline ${active ? 'bg-gh-panel text-gh-ink font-bold' : 'text-gh-ink hover:bg-gh-panel'}`}
                  aria-current={active ? 'page' : undefined}
                >
                  {item.label}
                </Link>
              </li>
            {/each}
          </ul>
          <div class="flex items-center gap-2 px-3 pt-3 pb-3 mt-1 border-t border-gh-line text-sm">
            <span class="text-gh-soft text-xs font-bold">{t.header.language}</span>
            <div class="flex items-center gap-0.5 border border-gh-line rounded-full p-0.5 bg-gh-panel" aria-label={t.header.language}>
              {@render langSwitch()}
            </div>
            <span class="ms-auto flex items-center gap-2">
              <span class="text-gh-soft text-xs font-bold">{t.header.theme}</span>
              <ThemeToggle label={t.header.themeToggle} />
            </span>
          </div>
        </nav>
      </div>
    {/if}
  </header>

  <main class="flex-1 w-full max-w-[1120px] mx-auto px-4 md:px-6 py-10">
    {@render children()}
  </main>

  <footer class="border-t border-[#e3b93e]/35 bg-gh-night text-[#f2ede0]">
    <div class="w-full max-w-[1120px] mx-auto px-4 md:px-6 py-10 grid gap-8 md:grid-cols-[1.4fr_1fr_1fr]">
      <div>
        <p class="m-0 mb-1.5 flex font-bold">
          <span dir="ltr" class="inline-flex items-center gap-2">
            <img
              src="/brand/logo-dark.png"
              alt=""
              width="24"
              height="24"
              class="shrink-0"
            />
            <span class="leading-none"
              ><span class="font-medium font-display text-[#f2ede0]">Global</span><span class="font-bold text-[#e3b93e]">Hilal</span
              ></span
            >
          </span>
        </p>
        <p class="m-0 text-sm text-[#b9c4c9] max-w-[38ch]">
          {t.footer.tagline}
        </p>
      </div>
      <nav aria-label={t.footer.site}>
        <p class="m-0 mb-2.5 text-sm font-bold">{t.footer.site}</p>
        <ul class="m-0 p-0 list-none flex flex-col gap-2 text-sm text-[#b9c4c9]">
          <li><Link href={withLocale(locale, '/today')} class="transition-colors hover:text-[#f2ede0]">{t.footer.todayDate}</Link></li>
          <li><Link href={withLocale(locale, '/calendar')} class="transition-colors hover:text-[#f2ede0]">{t.footer.calendar}</Link></li>
          <li><Link href={withLocale(locale, '/methodology')} class="transition-colors hover:text-[#f2ede0]">{t.footer.methodology}</Link></li>
        </ul>
      </nav>
      <div>
        <p class="m-0 mb-2.5 text-sm font-bold">{t.footer.developers}</p>
        <ul class="m-0 p-0 list-none flex flex-col gap-2 text-sm text-[#b9c4c9]">
          <li><Link href={withLocale(locale, '/docs')} class="transition-colors hover:text-[#f2ede0]">{t.footer.freeApi}</Link></li>
          <li><Link href={withLocale(locale, '/sources')} class="transition-colors hover:text-[#f2ede0]">{t.footer.sources}</Link></li>
          <li><Link href={withLocale(locale, '/contribute')} class="transition-colors hover:text-[#f2ede0]">{t.footer.reportSighting}</Link></li>
        </ul>
      </div>
    </div>
  </footer>
</div>
