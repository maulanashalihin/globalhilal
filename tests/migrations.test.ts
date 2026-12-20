import { describe, expect, test } from "bun:test";
import { readdirSync } from "node:fs";
import { MIGRATIONS } from "../src/server/migrations";

/**
 * Anti-drift guard: migrations are embedded via text imports, so a new
 * `migrations/*.sql` file that is never registered in MIGRATIONS silently
 * never runs. The registry must match the directory exactly, in order.
 */
describe("migration registry", () => {
	test("matches migrations/ directory in filename order", () => {
		const onDisk = readdirSync(new URL("../migrations/", import.meta.url))
			.filter((f) => f.endsWith(".sql"))
			.sort();
		expect(onDisk.length).toBeGreaterThan(0);
		expect(MIGRATIONS.map(([file]) => file)).toEqual(onDisk);
	});

	test("every registered migration carries SQL text", () => {
		for (const [file, sql] of MIGRATIONS) {
			expect(sql.length).toBeGreaterThan(0);
			expect(file.endsWith(".sql")).toBe(true);
		}
	});
});
