<script lang="ts">
  import { Link, router, usePage } from '@inertiajs/svelte'
  import Crescent from '../components/Crescent.svelte'
  import PublicLayout from '../components/PublicLayout.svelte'
  import StatusBadge from '../components/StatusBadge.svelte'
  import { dict, fmtDate, fmtNum, withLocale } from '../i18n'
  import type { CalendarMonthSlot, Locale, SharedPageProps } from '../../shared/types'

  let { years, selectedYear, months }: { years: number[]; selectedYear: number | null; months: CalendarMonthSlot[] } = $props()

  const page = usePage<SharedPageProps>()
  const locale = $derived((page.props.locale ?? 'en') as Locale)
  const t = $derived(dict(locale))
  const isAr = $derived(locale === 'ar')

  function pickYear(e: Event) {
    const y = (e.target as HTMLSelectElement).value
    router.get(withLocale(locale, '/calendar'), y ? { hijri_year: y } : {})
  }
</script>

<svelte:head>
  <title>{selectedYear ? t.calendar.title(fmtNum(selectedYear, locale)) : t.calendar.titleFallback} — GlobalHilal</title>
  <meta name="description" content={t.meta.calendarDescription} />
  <link rel="canonical" href={`https://globalhilal.com/${locale}/calendar`} />
  <meta property="og:title" content={`${selectedYear ? t.calendar.title(fmtNum(selectedYear, locale)) : t.calendar.titleFallback} — GlobalHilal`} />
  <meta property="og:type" content="website" />
  <meta property="og:url" content={`https://globalhilal.com/${locale}/calendar`} />
  <meta property="og:image" content="https://globalhilal.com/og.png" />
  <meta property="og:description" content={t.meta.calendarDescription} />
  <meta name="twitter:card" content="summary_large_image" />
</svelte:head>

<PublicLayout>
  <div class="flex items-end gap-4 flex-wrap mb-2">
    <div>
      <p class="m-0 mb-1 text-[0.72rem] font-bold uppercase tracking-[0.2em] text-gh-gold">{t.calendar.kicker}</p>
      <h1 class="m-0 tracking-tight text-[1.9rem] font-bold">{t.calendar.h1}</h1>
    </div>
    {#if years.length > 0}
      <label class="ms-auto flex items-center gap-2 text-sm text-gh-soft">
        {t.calendar.year}
        <select
          class="h-10 px-3 border border-gh-line rounded-md bg-surface text-gh-ink text-sm cursor-pointer"
          value={selectedYear ?? ''}
          onchange={pickYear}
        >
          {#each years as y (y)}
            <option value={y}>{t.common.hijriYear(fmtNum(y, locale))}</option>
          {/each}
        </select>
      </label>
    {/if}
  </div>
  <p class="mt-0 mb-7 text-sm text-gh-soft max-w-[64ch]">
    {t.calendar.intro}
  </p>

  {#if selectedYear === null}
    <p class="text-gh-soft">{t.calendar.noData}</p>
  {:else}
    <ol class="m-0 p-0 list-none grid gap-px bg-gh-line border border-gh-line rounded-lg overflow-hidden md:grid-cols-2">
      {#each months as m, i (m.hijri_month)}
        {@const monthPrimary = isAr ? m.month_ar : m.month_en}
        {@const monthSecondary = isAr ? m.month_en : m.month_ar}
        <li class="bg-surface p-6 flex flex-col gap-4 transition-colors hover:bg-gh-panel">
          <div class="flex gap-4 items-start">
            <span
              class={m.start_gregorian ? 'text-gh-gold-bright shrink-0 mt-0.5' : 'text-gh-soft shrink-0 mt-0.5'}
              aria-hidden="true"
            >
              {#if m.start_gregorian}
                <!-- Icon = the month-start hilal (early waxing crescent), not
                     the near-new end-of-month phase at day 29/30. Shown for
                     every month that has begun, including the current one. -->
                <Crescent day={6} bare size={48} id={`cal-moon-${m.hijri_month}`} />
              {:else}
                <svg width="48" height="48" viewBox="0 0 200 200" aria-hidden="true">
                  <circle cx="100" cy="100" r="99" fill="none" stroke="currentColor" stroke-width="10" stroke-dasharray="26 18" opacity="0.5" />
                </svg>
              {/if}
            </span>
            <div class="min-w-0">
              <p class={`m-0 mb-1 font-bold leading-snug ${isAr ? 'text-[1.35rem]' : 'text-[1.15rem]'}`}>
                <span class="text-gh-soft font-bold tabular-nums me-2">{fmtNum(String(i + 1).padStart(2, '0'), locale)}</span>{#if m.month_key}<Link href={withLocale(locale, `/hijri/${m.month_key}`)}>{monthPrimary}</Link>{:else}{monthPrimary}{/if}
              </p>
              <p class="m-0 flex">
                <span
                  class={`text-gh-soft ${isAr ? '' : 'font-arabic'}`}
                  lang={isAr ? 'en' : 'ar'}
                  dir={isAr ? 'ltr' : 'rtl'}
                >
                  {monthSecondary}
                </span>
              </p>
            </div>
          </div>
          <div class="mt-auto">
            {#if m.start_gregorian}
              <p class="m-0 mb-2.5 text-sm text-gh-soft tabular-nums">
                {fmtDate(m.start_gregorian, locale)}{#if m.length_days} · {t.common.days(fmtNum(m.length_days, locale))}{/if}
              </p>
              <StatusBadge status={m.status} {locale} />
            {:else}
              <p class="m-0 text-sm text-gh-soft">{t.calendar.awaiting}</p>
            {/if}
          </div>
        </li>
      {/each}
    </ol>
  {/if}
</PublicLayout>
