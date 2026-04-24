import assert from "node:assert/strict";
import test from "node:test";
import { query } from "../src/api/graphql.js";

test("query returns data payload", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = (async () =>
    new Response(JSON.stringify({ data: { ok: true } }), { status: 200 })) as typeof fetch;

  try {
    const data = await query<{ ok: boolean }>("{ ok }");
    assert.deepEqual(data, { ok: true });
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("query throws on GraphQL errors", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = (async () =>
    new Response(JSON.stringify({ errors: [{ message: "Bad query" }] }), { status: 200 })) as typeof fetch;

  try {
    await assert.rejects(() => query("{ nope }"), /Bad query/);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
