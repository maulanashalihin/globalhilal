<script lang="ts">
  import { Link, usePage } from '@inertiajs/svelte'
  import Crescent from '../components/Crescent.svelte'
  import PublicLayout from '../components/PublicLayout.svelte'
  import Stars from '../components/Stars.svelte'
  import StatusBadge from '../components/StatusBadge.svelte'
  import { dict, fmtDate, fmtNum, placeLabel, withLocale } from '../i18n'
  import type { Locale, SharedPageProps, TodayData } from '../../shared/types'

  let { today }: { today: TodayData | null } = $props()

  const page = usePage<SharedPageProps>()
  const locale = $derived((page.props.locale ?? 'en') as Locale)
  const t = $derived(dict(locale))
  const isAr = $derived(locale === 'ar')

  // Arabic pages lead with the Arabic month name; English pages with the
  // English one. The other name stays visible as a cross-reference.
  const monthPrimary = $derived(today ? (isAr ? today.hijri.month_ar : today.hijri.month_en) : '')
  const monthSecondary = $derived(today ? (isAr ? today.hijri.month_en : today.hijri.month_ar) : '')

  const title = $derived(
    today
      ? `${fmtNum(today.hijri.day, locale)} ${monthPrimary} ${fmtNum(today.hijri.year, locale)} — GlobalHilal`
      : 'GlobalHilal — Global moon-sighting Hijri calendar',
  )
  const canonical = `https://globalhilal.com/${locale}`
</script>

<svelte:head>
  <title>{title}</title>
  <meta name="description" content={t.meta.homeDescription} />
  <link rel="canonical" href={canonical} />
  <meta property="og:title" content={title} />
  <meta property="og:type" content="website" />
  <meta property="og:url" content={canonical} />
  <meta property="og:image" content="https://globalhilal.com/og.png" />
  <meta property="og:description" content={t.meta.homeDescription} />
  <meta name="twitter:card" content="summary_large_image" />
</svelte:head>

<PublicLayout>
  {#if today}
    <!-- Full-bleed night band: breaks out of the centered column and
         touches the header, closing with a gold "horizon" rule.
         margin-inline (not left/translate) keeps the breakout centered
         in RTL too, where the static inline position starts at the right. -->
    <section class="relative w-screen [margin-inline:calc((100%_-_100vw)/2)] -mt-10 overflow-hidden border-b border-[#e3b93e]/35 bg-gh-night text-[#f2ede0]">
      <div class="absolute inset-0 text-[#e3b93e]">
        <Stars count={110} />
      </div>
      <div class="relative mx-auto grid w-full max-w-[960px] items-center gap-10 px-4 py-12 md:grid-cols-[auto_1fr] md:gap-12 md:px-6 md:py-16">
        <div class="mx-auto text-[#e3b93e] md:mx-0">
          <Crescent day={today.hijri.day} size={160} id="home-moon" />
        </div>
        <div class="text-center md:text-start">
          <p class="m-0 mb-4 text-sm font-semibold tabular-nums text-[#e3b93e]">
            {t.home.kicker(fmtDate(today.gregorian.date, locale), fmtNum(today.hijri.day, locale))}
          </p>
          <h1
            class={`m-0 font-bold tracking-tight tabular-nums ${isAr ? 'text-[2.9rem] leading-[1.1] md:text-[4.6rem]' : 'text-[2.6rem] leading-[0.95] md:text-[4.15rem]'}`}
          >
            {fmtNum(today.hijri.day, locale)} {monthPrimary} {fmtNum(today.hijri.year, locale)}
          </h1>
          <p class="m-0 mt-3 flex justify-center md:justify-start">
            <span
              class={`text-[#e6dfcd] ${isAr ? 'text-[2rem] leading-[1.05]' : 'text-[3rem] leading-[1.05] font-arabic'}`}
              lang={isAr ? 'en' : 'ar'}
              dir={isAr ? 'ltr' : 'rtl'}
            >
              {monthSecondary}
            </span>
          </p>
          <p class="mt-6 mb-0">
            <StatusBadge status={today.determination.status} {locale} />
          </p>
        </div>
      </div>
    </section>

    {#if today.warning}
      <p class="mt-6 rounded-e-md border-s-4 border-gh-gold-bright bg-surface px-4 py-3 text-sm font-medium text-gh-ink shadow-sm">
        {t.warnings.provisional}
      </p>
    {/if}

    <section class="mt-12 grid gap-10 md:grid-cols-[1.55fr_1fr] md:gap-12">
      <div>
        <h2 class="m-0 mb-5 text-[1.4rem] font-bold leading-snug tracking-tight">{t.home.evidence}</h2>
        <p class="m-0 mb-6 max-w-[65ch] text-[1.05rem] leading-[1.75]">
          {today.determination.decision_summary}
        </p>
        {#if today.determination.sighted_in.length > 0}
          <ul class="m-0 mb-7 p-0 list-none flex flex-col">
            {#each today.determination.sighted_in as place (place)}
              <li class="flex gap-3 py-3 border-t border-gh-line text-[0.95rem] leading-relaxed">
                <svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" class="text-gh-gold-bright shrink-0 mt-0.5" aria-hidden="true">
                  <path d="M8 14s5-4.6 5-8a5 5 0 1 0-10 0c0 3.4 5 8 5 8Z" />
                  <circle cx="8" cy="6" r="1.8" />
                </svg>
                <span><strong>{t.home.sightedIn(placeLabel(place, locale))}</strong>{t.home.sightedInNote}</span>
              </li>
            {/each}
          </ul>
        {/if}
        <p class="m-0 text-[0.95rem]">
          <Link href={withLocale(locale, `/hijri/${today.hijri.month_key}`)} class="font-semibold text-gh-ink underline decoration-gh-gold-bright decoration-2 underline-offset-4">
            {t.common.readRuling}
          </Link>
        </p>
      </div>
      <aside class="h-fit border-s-4 border-gh-gold-bright bg-surface shadow-sm rounded-e-md p-6 md:sticky md:top-24">
        <p class="m-0 text-[0.95rem] font-bold">{t.common.nextWatching}</p>
        <p class="m-0 mt-2.5 text-[1.75rem] font-bold leading-[1.15] tabular-nums">{fmtDate(today.next_observation_date, locale)}</p>
        <p class="m-0 mt-3 text-[0.95rem] leading-[1.7] text-gh-soft">
          {t.home.nextWatchingNote}
        </p>
      </aside>
    </section>

    <section class="mt-10 border-t border-gh-line pt-6 flex gap-4 items-baseline flex-wrap">
      <p class="m-0 text-[0.95rem] leading-relaxed text-gh-soft">
        {t.home.apiCta}
        <Link href={withLocale(locale, '/docs')} class="font-semibold text-gh-ink underline decoration-gh-gold-bright decoration-2 underline-offset-4">{t.home.apiCtaLink}</Link>.
      </p>
    </section>
  {:else}
    <section class="relative w-screen [margin-inline:calc((100%_-_100vw)/2)] -mt-10 overflow-hidden border-b border-[#e3b93e]/35 bg-gh-night px-6 py-20 text-center text-[#f2ede0]">
      <div class="absolute inset-0 text-[#e3b93e]">
        <Stars count={110} />
      </div>
      <h1 class="relative m-0 mb-3 tracking-tight text-[2.6rem] font-bold">GlobalHilal</h1>
      <p class="relative m-0 text-[#e3b93e]">
        {t.home.empty}
      </p>
    </section>
  {/if}
</PublicLayout>

<!-- dev-repro -->
