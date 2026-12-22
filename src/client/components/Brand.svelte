<script lang="ts">
  import { Link } from '@inertiajs/svelte'

  let { href, class: className = '' }: { href: string; class?: string } = $props()
</script>

<Link
  href={href}
  dir="ltr"
  class={`inline-flex items-center gap-2 font-bold text-gh-ink tracking-tight hover:no-underline ${className}`}
>
  <!-- G-crescent mark (generated PNG): deep mustard in light (the
       generated C's own gold, clearly visible as a chunky shape on
       paper), bright gold in dark. Wordmark text stays ink in light
       for legibility and turns gold only in dark. -->
  <img
    src="/brand/logo-mustard.png"
    alt=""
    width="28"
    height="28"
    class="dark:hidden shrink-0"
  />
  <img
    src="/brand/logo-dark.png"
    alt=""
    width="28"
    height="28"
    class="hidden dark:block shrink-0"
  />
  <span class="leading-none font-display"
    ><span class="font-medium">Global</span><span class="font-bold dark:text-gh-gold">Hilal</span></span
  >
</Link>
