/**
 * `bun run scripts/compile.ts [outfile]` — AOT production build.
 *
 * Requires Bun >= 1.5.0 (`bun compile`, the AOT compiler, does not
 * exist in older Bun — their `--compile` produces a bytecode bundle
 * that still runs on the JIT and is NOT this). Builds client assets,
 * then compiles `src/index.ts` to a native executable for the HOST
 * platform (run this in a Linux container matching the server arch
 * for VPS deploys — see prompts/deploy-systemd.txt). Two things ride
 * along:
 *
 * - dist/ and the tracked public/ files are embedded into the binary
 *   through a Bun.build plugin that claims the `./embedded-assets`
 *   specifier and substitutes the manifest + asset contents (base64,
 *   binary-safe) read at build time, so the binary serves /assets/*
 *   and /og.png with nothing extra on disk. Plain `bun run` and tests
 *   never see the plugin; they load the empty placeholder in
 *   src/server/embedded-assets.ts and fall through to disk. public/
 *   is an explicit allowlist below — never walk the whole directory:
 *   local untracked files must not be swept into the binary. Extend
 *   the list as tracked public files are added.
 * - `--disallow-code-generation-from-strings=strict`: the compiled
 *   executable refuses eval()/new Function() and every other way to
 *   run code from a string, including inside dependencies.
 *
 * The Svelte SSR bundle (dist/ssr.js) needs no embedding help: the
 * constant-path dynamic import in inertia.ts is bundled by Bun.build.
 *
 * Migrations need no help here — they are already embedded via
 * text imports in src/server/migrations.ts. What stays external
 * by design: .env (injected via systemd EnvironmentFile) and the
 * data/ directory (SQLite + uploads).
 */
import { existsSync, readdirSync, readFileSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import { buildClientAssets } from '../src/server/assets'

const [major, minor] = Bun.version.split('.').map(Number)
if ((major ?? 0) < 1 || ((major ?? 0) === 1 && (minor ?? 0) < 5)) {
	console.error(`AOT compile requires Bun >= 1.5.0 (found ${Bun.version}); older Bun only bundles bytecode that still runs on the JIT.`)
	process.exit(1)
}

// `bun run build` never deletes: dist/assets accumulates every past
// build locally. Prune before rebuilding so only the fresh outputs
// are embedded (the container/CI archive build starts clean anyway).
rmSync('dist/assets', { recursive: true, force: true })
await buildClientAssets()

const manifest = JSON.parse(readFileSync('dist/manifest.json', 'utf8')) as unknown
const files: Record<string, string> = {}
for (const name of readdirSync('dist/assets').sort()) {
	files[name] = readFileSync(join('dist/assets', name)).toString('base64')
}

const publicFiles: Record<string, string> = {}
for (const rel of [
	'og.png',
	'brand/logo-mustard.png',
	'brand/logo-dark.png',
	'brand/favicon.png',
]) {
	if (existsSync(join('public', rel))) {
		publicFiles[rel] = readFileSync(join('public', rel)).toString('base64')
	}
}

const embedAssets: Bun.BunPlugin = {
	name: 'embed-dist-assets',
	setup(build) {
		build.onResolve({ filter: /embedded-assets/ }, (args) => ({
			path: args.path,
			namespace: 'embed-dist-assets',
		}))
		build.onLoad({ filter: /.*/, namespace: 'embed-dist-assets' }, () => ({
			contents: `export const manifest = ${JSON.stringify(manifest)};\nexport const files = ${JSON.stringify(files)};\nexport const publicFiles = ${JSON.stringify(publicFiles)};`,
			loader: 'js',
		}))
	}
}

const outfile = process.argv[2] ?? 'server'
const result = await Bun.build({
	entrypoints: ['src/index.ts'],
	compile: {
		outfile,
		// Bun.build's compile defaults to a bytecode bundle (aot: false);
		// the AOT compiler is opt-in here and only builds for the host
		// platform, hence the Linux container in the deploy prompts.
		aot: true,
		disallowCodeGenerationFromStrings: 'strict',
	},
	plugins: [embedAssets],
})
if (!result.success) {
	console.error(result.logs.map(String).join('\n'))
	process.exit(1)
}
console.log(`compiled ${outfile} (${Object.keys(files).length} assets + ${Object.keys(publicFiles).length} public files embedded, strict code generation)`)
