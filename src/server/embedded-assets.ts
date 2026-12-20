/**
 * Placeholder for AOT builds — do not edit by hand.
 *
 * `scripts/compile.ts` intercepts imports of this module through a
 * Bun.build plugin and substitutes the real `dist/` contents
 * (manifest + asset files) and the tracked `public/` files computed
 * at compile time, so a compiled binary serves /assets/* and
 * /og.png with nothing extra on disk. File contents are base64
 * (binary-safe: images must not pass through utf8). Plain `bun run`,
 * the dev server, and tests never trigger the plugin: this empty
 * placeholder loads instead and `assets.ts` falls through to disk.
 */
import type { InertiaAssets } from './inertia'

export const manifest: InertiaAssets | null = null
export const files: Record<string, string> = {}
export const publicFiles: Record<string, string> = {}
