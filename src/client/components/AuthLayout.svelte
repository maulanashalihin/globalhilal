<script lang="ts">
  import Brand from './Brand.svelte'
  import ThemeToggle from './ThemeToggle.svelte'

  let { children }: { children: import('svelte').Snippet } = $props()
</script>

<main
  class="relative min-h-screen flex items-center justify-center p-6 bg-gh-sky"
>
  <div class="absolute top-4 end-4">
    <ThemeToggle />
  </div>
  <div
    class="w-full max-w-[400px] bg-surface border-s-4 border-gh-gold-bright rounded-e-md shadow-card p-8"
  >
    <div class="flex justify-center mb-6">
      <Brand href="/" />
    </div>
    {@render children()}
  </div>
</main>
