import { cleanup, createEvent, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { Answer, Contract, Step } from "../lib/types";
import { AskPage } from "./AskPage";

const contract = (id: string, title: string, parties: string): Contract => ({
  contract_id: id, title, contract_type: "supply", parties, pages: 3, uploaded: false,
});
const CONTRACTS = [
  contract("C001", "Supply Agreement", "Acme Ltd; Bolt Inc."),
  contract("C002", "Maintenance Agreement", "Cedar LLC; Dune Corp."),
  contract("C003", "Service Agreement", "unknown"),
];
const ANSWER: Answer = {
  status: "answered", answer: "Sixty days.", missing_information: "", route: "single",
  claims: [{ text: "Sixty days.", citations: [{ clause_id: "C001:2", quote: "sixty (60) days" }] }],
  portfolio: null, closest_clauses: [], clause_headings: {}, latency_ms: 1200, cost_usd: 0.01,
  mode: "adaptive", steps: [], verification: null, saved_at: null,
};
const event = (name: string, data: unknown) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;

let asked: unknown[];
let stream: ReadableStreamDefaultController<Uint8Array>;
let upload: () => Response;
const send = (name: string, data: unknown) => stream.enqueue(new TextEncoder().encode(event(name, data)));

beforeEach(() => {
  asked = [];
  upload = () => Response.json({ detail: "No text layer." }, { status: 422 });
  Element.prototype.scrollIntoView = vi.fn();
  vi.stubGlobal("matchMedia", () => ({ matches: false }));
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    if (url === "/ask/stream") {
      asked.push(JSON.parse(init!.body as string));
      return new Response(new ReadableStream({ start: (c) => void (stream = c) }));
    }
    if (url === "/contracts") return init?.method === "POST" ? upload() : Response.json(CONTRACTS);
    return Response.json({ detail: "Not needed here." }, { status: 404 });
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open() {
  const view = render(<AskPage ready budget={{ spent_usd: 1.5, limit_usd: 2.5 }} onSpent={() => {}} />);
  await screen.findByRole("option", { name: /Acme/, hidden: true });
  return { user: userEvent.setup(), main: view.container.querySelector("main")! };
}
const picker = (name = "Contract") => screen.getByRole<HTMLInputElement>("combobox", { name });
const question = () => screen.getByLabelText<HTMLTextAreaElement>(/^(Your question|Ask another)/);

test("a question needs a contract, and Enter sends it", async () => {
  const { user } = await open();
  await user.type(question(), "How long?{Enter}");
  expect(asked).toEqual([]);
  await user.click(picker());
  await user.click(screen.getByRole("option", { name: /Acme/ }));
  await user.type(question(), "{Shift>}{Enter}{/Shift}Really?");
  expect(asked).toEqual([]);
  await user.type(question(), "{Enter}");
  expect(asked).toEqual([
    { question: "How long?\nReally?", contract_ids: ["C001"], mode: "adaptive" },
  ]);
});

test("Enter that ends an IME composition does not send", async () => {
  const { user } = await open();
  await user.click(screen.getByLabelText("All contracts"));
  await user.type(question(), "Which renew?");
  fireEvent.keyDown(question(), { key: "Enter", isComposing: true });
  expect(asked).toEqual([]);
});

test("the picker works by keyboard: search, move, choose and cancel", async () => {
  const { user } = await open();
  await user.click(picker());
  expect(picker().getAttribute("aria-expanded")).toBe("true");
  await user.keyboard("agreement{ArrowDown}");
  const active = document.getElementById(picker().getAttribute("aria-activedescendant")!)!;
  expect(active.textContent).toMatch(/Cedar LLC and Dune Corp\./);
  await user.keyboard("{Enter}");
  expect(picker().value).toBe("Cedar LLC and Dune Corp.");
  expect(picker().getAttribute("aria-expanded")).toBe("false");
  expect(asked).toEqual([]);

  await user.keyboard("{ArrowDown}service{Escape}");
  expect(picker().value).toBe("Cedar LLC and Dune Corp.");
  await user.keyboard("{ArrowDown}C003");
  expect(screen.getAllByRole("option")).toHaveLength(1);
  // Without known parties, the title is the name.
  expect(screen.getByRole("option").textContent).toMatch(/^Service Agreement/);
  await user.clear(picker());
  await user.keyboard("zebra");
  expect(screen.queryByRole("option")).toBeNull();
  expect(screen.getByText(/No contract matches/)).toBeTruthy();
});

test("comparing a contract with itself is not allowed", async () => {
  const { user } = await open();
  await user.click(screen.getByLabelText("Compare two"));
  for (const name of ["First contract", "Second contract"]) {
    await user.click(picker(name));
    await user.keyboard("acme{Enter}");
  }
  await user.type(question(), "Which is longer?{Enter}");
  expect(screen.getByText(/two different contracts/)).toBeTruthy();
  expect(asked).toEqual([]);
  await user.click(picker("Second contract"));
  await user.keyboard("cedar{Enter}");
  await user.type(question(), "{Enter}");
  expect(asked).toEqual([expect.objectContaining({ contract_ids: ["C001", "C002"] })]);
});

test("all contracts sends no IDs, and the first answer can be asked for alone", async () => {
  const { user } = await open();
  await user.click(screen.getByLabelText("All contracts"));
  await user.click(screen.getByLabelText("First answer only"));
  expect(screen.getByText(/\$1\.50 of the \$2\.50/)).toBeTruthy();
  await user.type(question(), "Which renew?{Enter}");
  expect(asked).toEqual([{ question: "Which renew?", contract_ids: [], mode: "baseline" }]);
});

test("an example fills in the question without spending anything", async () => {
  const { user } = await open();
  await user.click(screen.getByRole("button", { name: /Master Batch Records/ }));
  expect(question().value).toMatch(/Master Batch Records/);
  expect(picker().value).toMatch(/Cedar/);
  expect(document.activeElement).toBe(question());
  expect(asked).toEqual([]);
});

async function askAboutAll() {
  const page = await open();
  await page.user.click(screen.getByLabelText("All contracts"));
  await page.user.type(question(), "Which renew?{Enter}");
  return page;
}

test("the status line follows the steps that arrive, then the answer replaces it", async () => {
  const { user } = await askAboutAll();
  expect(screen.getByText("Working out what to look up")).toBeTruthy();
  const step = (kind: Step["kind"], title: string, detail: Step["detail"]) =>
    send("step", { kind, title, detail });
  step("escalate", "", { why: "outside the register" });
  step("tool", "search_clauses", { query: "renewal term", clause_ids: ["C001:2"] });
  expect(await screen.findByText("Reading what mentions \u201crenewal term\u201d")).toBeTruthy();
  step("verify", "", { accepted: false, issue: "incomplete", reason: "Misses 3." });
  expect(await screen.findByText(/not good enough, looking again/)).toBeTruthy();
  expect(screen.getByText("It left out a condition or exception. Misses 3.")).toBeTruthy();

  send("answer", ANSWER);
  expect(await screen.findByText("How I found this")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Stop" })).toBeNull();
  await user.click(screen.getByRole("button", { name: "Ask another question" }));
  expect(document.activeElement).toBe(question());
  expect(question().value).toBe("");
});

const early = () => {
  const { portfolio, closest_clauses, latency_ms, cost_usd, mode, steps, verification, saved_at, ...first } = ANSWER;
  send("first_answer", first);
};
async function askAboutOne() {
  const page = await open();
  await page.user.click(picker());
  await page.user.click(screen.getByRole("option", { name: /Acme/ }));
  await page.user.type(question(), "How long?{Enter}");
  early();
  await screen.findByText("Still checking this");
  return page;
}

test("a first answer can be read while it is checked, and stays when it passes", async () => {
  const { user } = await askAboutOne();
  expect(screen.getByText("Sixty days.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Copy answer" })).toBeNull();
  const quote = screen.getByRole("button", { name: /sixty \(60\) days/ });
  expect(quote.getAttribute("aria-pressed")).toBe("true");
  // The reader looks elsewhere while the check runs, and is left there.
  send("step", { kind: "retrieve", title: "", detail: { clause_ids: ["C001:9"] } });
  await user.click(await screen.findByRole("button", { name: "Clause 9" }));
  send("step", { kind: "verify", title: "", detail: { accepted: true } });
  send("answer", ANSWER);
  expect(await screen.findByText("Answered")).toBeTruthy();
  expect(screen.queryByText("Still checking this")).toBeNull();
  expect(screen.getByRole("button", { name: "Copy answer" })).toBeTruthy();
  expect(quote.isConnected).toBe(true); // the same element, so nothing jumped
  expect(quote.getAttribute("aria-pressed")).toBe("false");
});

test("a first answer that fails the check leaves the page at once", async () => {
  await askAboutOne();
  send("step", { kind: "verify", title: "", detail: { accepted: false, issue: "wrong_clause", reason: "" } });
  expect(await screen.findByText(/not good enough, looking again/)).toBeTruthy();
  expect(screen.queryByText("Sixty days.")).toBeNull();
  expect(screen.queryByText("Still checking this")).toBeNull();
});

test("stopping or failing during the check takes the first answer away", async () => {
  const { user } = await askAboutOne();
  await user.click(screen.getByRole("button", { name: "Stop" }));
  expect(screen.queryByText("Sixty days.")).toBeNull();
  expect(question().value).toBe("How long?");
  cleanup();
  await askAboutOne();
  send("error", { message: "The server went away." });
  expect(await screen.findByText("The server went away.")).toBeTruthy();
  expect(screen.queryByText("Sixty days.")).toBeNull();
});

test("Stop ends the run and keeps the question", async () => {
  const { user } = await askAboutAll();
  await user.click(screen.getByRole("button", { name: "Stop" }));
  expect(question().value).toBe("Which renew?");
  expect(document.activeElement).toBe(question());
  expect(screen.queryByRole("button", { name: "Stop" })).toBeNull();
});

test("a failure is explained and the question is kept", async () => {
  await askAboutAll();
  send("error", { message: "The spending limit was reached." });
  const alert = await screen.findByRole("alert");
  expect(within(alert).getByText("The spending limit was reached.")).toBeTruthy();
  expect(question().value).toBe("Which renew?");
});

const SAVED: Answer = {
  ...ANSWER, cost_usd: 0, saved_at: "2026-12-22T10:00:00+00:00",
  steps: [{ kind: "retrieve", title: "", detail: { clause_ids: ["C001:2"] } }],
};
async function savedAnswer() {
  const page = await askAboutAll();
  send("answer", SAVED);
  await screen.findByRole("button", { name: "Check again" });
  return page;
}
const checkAgain = () => screen.getByRole("button", { name: "Check again" });

test("a saved answer shows how it was found and claims no cost", async () => {
  await savedAnswer();
  expect(screen.getByText("Found the closest clauses")).toBeTruthy();
  expect(screen.getByText(/it cost nothing this time/)).toBeTruthy();
  expect(screen.queryByText(/Took .* seconds/)).toBeNull();
});

test("Check again asks the same thing afresh, whatever the form says now", async () => {
  const { user } = await savedAnswer();
  await user.click(screen.getByLabelText("First answer only"));
  await user.type(question(), "Something new");
  await user.click(checkAgain());
  expect(asked).toEqual([
    { question: "Which renew?", contract_ids: [], mode: "adaptive" },
    { question: "Which renew?", contract_ids: [], mode: "adaptive", fresh: true },
  ]);
  send("answer", ANSWER);
  await waitFor(() => expect(screen.queryByText(/saved answer/)).toBeNull());
  expect(question().value).toBe("Something new");
});

test("a stopped or failed check leaves the question in the form", async () => {
  const { user } = await savedAnswer();
  await user.click(checkAgain());
  await user.click(screen.getByRole("button", { name: "Stop" }));
  expect(question().value).toBe("Which renew?");
  cleanup();
  const again = await savedAnswer();
  await again.user.click(checkAgain());
  send("error", { message: "The server went away." });
  expect(await screen.findByText(/still below/)).toBeTruthy();
  expect(question().value).toBe("Which renew?");
});

const PDF = new File(["%PDF"], "lease.pdf", { type: "application/pdf" });
const UPLOADED = { ...contract("U001", "lease", ""), uploaded: true };

test("a refused upload says why; an accepted one is selected", async () => {
  const { user } = await open();
  const input = screen.getByLabelText("Contract PDF");
  await user.upload(input, PDF);
  expect((await screen.findByRole("alert")).textContent).toBe("No text layer.");
  upload = () => Response.json(UPLOADED, { status: 201 });
  await user.upload(input, PDF);
  await waitFor(() => expect(picker().value).toBe("lease"));
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByRole("group", { name: "Your uploads", hidden: true })).toBeTruthy();
  expect(await screen.findByRole("img", { name: "U001, page 1" })).toBeTruthy();
});

test("a PDF can be dropped anywhere on the page, and other files are refused", async () => {
  const { main } = await open();
  const drag = (type: "dragOver" | "drop", files: File[]) => {
    const e = createEvent[type](main, { dataTransfer: { types: ["Files"], files } });
    fireEvent(main, e);
    return e;
  };
  // Otherwise the browser would leave the app to open the file.
  expect(drag("dragOver", []).defaultPrevented).toBe(true);
  expect(screen.getByText("Drop your PDF to read it here")).toBeTruthy();
  drag("drop", [new File(["x"], "notes.txt", { type: "text/plain" })]);
  expect((await screen.findByRole("alert")).textContent).toMatch(/notes\.txt is not a PDF/);
  expect(screen.queryByText("Drop your PDF to read it here")).toBeNull();
  upload = () => Response.json(UPLOADED, { status: 201 });
  drag("drop", [PDF]);
  await waitFor(() => expect(picker().value).toBe("lease"));
});

test("without contracts, the picker does not blame the search", async () => {
  render(<AskPage ready={false} budget={null} onSpent={() => {}} />);
  await userEvent.click(picker());
  expect(screen.getByText("The contracts have not loaded.")).toBeTruthy();
});
