import { afterEach, expect, test, vi } from "vitest";
import { ask, readEvents } from "./api";

const bytes = (parts: Uint8Array[]) =>
  new ReadableStream<Uint8Array>({
    start(c) {
      parts.forEach((p) => c.enqueue(p));
      c.close();
    },
  });
const encode = (s: string) => new TextEncoder().encode(s);
const request = { question: "q", contract_ids: ["C001"], mode: "adaptive" as const };
const reply = (body: string) =>
  vi.stubGlobal("fetch", async () => new Response(bytes([encode(body)])));

afterEach(() => vi.unstubAllGlobals());

test("events survive being cut anywhere, even inside a character", async () => {
  const raw = encode('event: step\ndata: {"t":"§ 1"}\n\nevent: answer\ndata: {"a":1}\n\n');
  for (let cut = 1; cut < raw.length; cut++) {
    const got = [];
    for await (const e of readEvents(bytes([raw.slice(0, cut), raw.slice(cut)]))) got.push(e);
    expect(got).toEqual([
      { event: "step", data: { t: "§ 1" } },
      { event: "answer", data: { a: 1 } },
    ]);
  }
});

test("ask reports steps and the first answer, then resolves with the answer", async () => {
  reply('event: step\ndata: {"kind":"plan"}\n\nevent: first_answer\ndata: {"answer":"maybe"}\n\nevent: answer\ndata: {"answer":"yes"}\n\n');
  const steps: unknown[] = [];
  const early: unknown[] = [];
  const answer = await ask(request, (s) => steps.push(s), (a) => early.push(a), new AbortController().signal);
  expect([steps, early, answer]).toEqual([[{ kind: "plan" }], [{ answer: "maybe" }], { answer: "yes" }]);
});

test("an error event or a dropped connection rejects", async () => {
  const run = () => ask(request, () => {}, () => {}, new AbortController().signal);
  reply('event: error\ndata: {"message":"The spending limit was reached."}\n\n');
  await expect(run()).rejects.toThrow("spending limit");
  reply('event: step\ndata: {"kind":"plan"}\n\n');
  await expect(run()).rejects.toThrow("closed before the answer");
});
