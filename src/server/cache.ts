/**
 * CDN cache middleware for Cloudflare edge caching.
 *
 * Two modes:
 *  - `cacheablePublic(sMaxAge, swr)` — for public pages whose HTML is
 *    identical for all visitors (no auth.user in Inertia props). Sets
 *    `Cache-Control: public, s-maxage=N, stale-while-revalidate=M` on
 *    200 HTML responses (browser visits only — Inertia XHR is excluded).
 *  - `noStore` — for auth pages and /api/* endpoints that return
 *    user-specific data. Sets `Cache-Control: private, no-store`.
 *
 * ## Public page pattern
 *
 * Public pages must render with `{ public: true }` in the Inertia adapter
 * so `auth.user` and `flash` are excluded from the page props. This makes
 * the HTML user-agnostic → CF can cache it. The client fetches user
 * identity separately via `GET /api/session` after hydration.
 *
 * Locales live in the URL path (`/en/...`, `/ar/...`), so each language
 * is a separate edge cache key by construction — no cookie/header cache
 * rules needed. The origin still sets `Content-Language` naming the
 * rendered locale on every 200 response (HTML and XHR JSON).
 *
 * ```ts
 * import { cacheablePublic } from "../cache";
 *
 * app.use("*", cacheablePublic(300, 600)); // 5 min TTL, 10 min SWR
 * app.get("/", (c) =>
 *   c.var.inertia.render("Home", { title: "Welcome" }, { public: true }),
 * );
 * ```
 *
 * ## SPA cache-key separation
 *
 * Inertia XHR navigations carry `X-Inertia: true` and are excluded from
 * the public cache header. The client also appends `?_spa=1` to XHR URLs
 * (see `app.tsx`) so CF caches JSON and HTML under separate keys.
 */
import type { Next } from "hono";
import type { Context } from "hono";
import type { AppEnv } from "./inertia-middleware";

/**
 * Set `Cache-Control: public, s-maxage=N, stale-while-revalidate=M` on
 * successful HTML responses (status 200, non-XHR). Inertia XHR responses
 * are skipped — they are small and cached separately via the `_spa` query
 * param the client adds.
 *
 * `Content-Language` names the rendered locale on every 200 response (HTML
 * *and* XHR JSON). No `Vary` is needed: the locale is part of the URL path,
 * so the edge already keys each language separately.
 */
export const cacheablePublic =
	(sMaxAge: number, swr: number) =>
	async (c: Context<AppEnv>, next: Next) => {
		await next();
		if (c.res.status === 200) {
			c.res.headers.set("Content-Language", c.get("locale"));
			if (!c.req.header("x-inertia")) {
				c.res.headers.set(
					"Cache-Control",
					`public, s-maxage=${sMaxAge}, stale-while-revalidate=${swr}`,
				);
			}
		}
	};

/**
 * Set `Cache-Control: private, no-store` on all responses. Use on auth
 * pages and /api/* endpoints that return user-specific data.
 */
export const noStore = async (c: Context<AppEnv>, next: Next) => {
	await next();
	c.res.headers.set("Cache-Control", "private, no-store");
};

/**
 * Canonicalize `?_spa=1` (and version-key `?v=`) browser document loads
 * back to the clean URL. The client sends both on every XHR, but a stray
 * param on a document load must never render: it would leak into page.url
 * and the address bar, and the HTML would be cached under the XHR key —
 * later Inertia visits then receive HTML instead of JSON and the client
 * renders it in its error dialog. XHR itself (which carries `x-inertia`)
 * is untouched and still returns JSON. Mount globally, before routes.
 */
export const stripSpaParam = async (c: Context<AppEnv>, next: Next) => {
	if (
		c.req.method === "GET" &&
		!c.req.header("x-inertia") &&
		(c.req.query("_spa") !== undefined || c.req.query("v") !== undefined)
	) {
		let pathname: string;
		let search: string;
		try {
			const url = new URL(c.req.url, "http://localhost");
			url.searchParams.delete("_spa");
			url.searchParams.delete("v");
			pathname = url.pathname;
			search = url.searchParams.toString();
		} catch {
			return next();
		}
		return c.redirect(`${pathname}${search ? `?${search}` : ""}`, 302);
	}
	await next();
};
