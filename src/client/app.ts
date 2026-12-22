/**
 * Client entry. Bootstraps Inertia v3 + Svelte 5.
 * When the page was server-rendered (data-server-rendered attribute) we
 * hydrate; otherwise we do a plain client mount.
 *
 * On boot, fetches user identity via `GET /api/session` — decoupled from
 * Inertia page props so public page HTML stays identical for all visitors
 * (CDN-cacheable). Public page components read user state from the session
 * store (`session`), not from Inertia props.
 *
 * SPA cache-key separation (dulak standard): XHR navigations carry
 * `?_spa=1&v=<bundle version>`. `_spa` separates the JSON cache key from
 * the HTML key; `v` pins one asset generation per key so a pre-deploy
 * payload can never be served to a new bundle. The server only marks a
 * payload cacheable when `v` equals its own version, strips both params
 * from the canonical page URL, and 302s stray document loads carrying
 * them — otherwise HTML ends up cached under the XHR key and the next
 * visit receives HTML instead of JSON (Inertia error dialog).
 */
import { createInertiaApp, router } from "@inertiajs/svelte";
import { mount, hydrate } from "svelte";
import { notFoundPage, pages } from "./pages";
import { loadSession } from "./session";
import "./.tailwind.css";
import "./styles.css";

const resolve = (name: string) =>
	pages[`./pages/${name}.svelte`] ?? notFoundPage;

/** Read the CSP nonce from the <meta name="csp-nonce"> tag set by the server.
 *  Used by Inertia for inline styles (progress bar, error modal) so they
 *  pass a strict CSP without 'unsafe-inline'. */
const cspNonce =
	document.querySelector('meta[name="csp-nonce"]')?.getAttribute("content") ??
	undefined;

// Fetch user session once on boot — decoupled from Inertia page props so
// public page HTML stays identical for all visitors (CDN-cacheable).
void loadSession();

// Version-keyed edge cache (dulak standard): every XHR carries this
// bundle's version so each generation gets its own cache key. Seeded from
// the booted page (see setup), refreshed on every successful visit.
// Neither param may survive into the address bar: after navigation both
// are stripped so reloads/bookmarks hit the canonical HTML cache.
let currentVersion: string | undefined;
router.on("before", (event) => {
	const url = new URL(event.detail.visit.url);
	url.searchParams.set("_spa", "1");
	if (currentVersion) url.searchParams.set("v", currentVersion);
	event.detail.visit.url = url;
});
router.on("success", (event) => {
	const page = event.detail.page as unknown as { version?: unknown };
	if (typeof page.version === "string" && page.version.length > 0) {
		currentVersion = page.version;
	}
	const url = new URL(window.location.href);
	if (url.searchParams.has("_spa") || url.searchParams.has("v")) {
		url.searchParams.delete("_spa");
		url.searchParams.delete("v");
		window.history.replaceState(window.history.state, "", url.toString());
	}
});

createInertiaApp({
	id: "app",
	resolve,
	nonce: cspNonce,
	setup({ el, App, props }) {
		if (!el) throw new Error("Root element #app not found");
		// Seed the version-keyed cache from the booted page (covers the
		// very first visit, before any success event fires). `props` here
		// is the inner page props; the version lives in the inlined
		// data-page JSON next to the mount point.
		const booted = props as unknown as { version?: unknown };
		if (typeof booted.version === "string" && booted.version.length > 0) {
			currentVersion = booted.version;
		} else {
			try {
				const raw = document
					.querySelector('script[data-page="app"]')
					?.textContent;
				const v = raw
					? (JSON.parse(raw) as { version?: unknown }).version
					: undefined;
				if (typeof v === "string" && v.length > 0) currentVersion = v;
			} catch {
				// Malformed payload — visits simply omit ?v and the
				// server answers no-store (safe fallback).
			}
		}
		if (el.hasAttribute("data-server-rendered")) {
			hydrate(App, { target: el, props });
		} else {
			mount(App, { target: el, props });
		}
	},
	progress: { color: "#059669" },
});
