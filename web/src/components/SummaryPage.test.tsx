import { cleanup, createEvent, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { SummaryPage } from "./SummaryPage";

const PDF = new File(["%PDF"], "lease.pdf", { type: "application/pdf" });
const word = (leftOut = "0") =>
  new Response("PK", { headers: { "X-Cost-Usd": "0.0301", "X-Left-Out": leftOut } });
const refused = (detail: string, status: number) => Response.json({ detail }, { status });

let sent: string[];
let estimate: () => Response;
let summary: () => Response;

beforeEach(() => {
  sent = [];
  estimate = () => Response.json({ title: "lease", pages: 12, cost_usd: 0.034 });
  summary = () => word();
  vi.stubGlobal("fetch", async (url: string) => {
    sent.push(url);
    return url === "/summaries" ? summary() : estimate();
  });
  URL.createObjectURL = () => "blob:word";
  URL.revokeObjectURL = vi.fn();
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function open() {
  const onSpent = vi.fn();
  const { container } = render(<SummaryPage ready onSpent={onSpent} />);
  const user = userEvent.setup();
  const choose = (file: File) => user.upload(screen.getByLabelText("PDF to summarise"), file);
  return { user, choose, onSpent, main: container.querySelector("main")! };
}

test("the cost comes first, and the Word file only after a yes", async () => {
  const { user, choose, onSpent } = open();
  await choose(PDF);
  expect(await screen.findByText("$0.03")).toBeTruthy();
  expect(screen.getByText("12 pages")).toBeTruthy();
  expect(sent).toEqual(["/summaries/estimate"]);
  await user.click(screen.getByRole("button", { name: "Make my summary" }));
  const link = await screen.findByRole("link", { name: "Download the Word file" });
  expect(link.getAttribute("href")).toBe("blob:word");
  expect(link.getAttribute("download")).toBe("lease summary.docx");
  expect(screen.getByText(/It cost \$0\.03/)).toBeTruthy();
  expect(screen.queryByText(/left out/)).toBeNull();
  expect(onSpent).toHaveBeenCalledOnce();
});

test("points that were left out are mentioned", async () => {
  summary = () => word("2");
  const { user, choose } = open();
  await choose(PDF);
  await user.click(await screen.findByRole("button", { name: "Make my summary" }));
  expect(await screen.findByText(/I left out 2 points/)).toBeTruthy();
});

test("a refused PDF says why and another can be chosen", async () => {
  estimate = () => refused("The PDF has no text layer.", 422);
  const { choose } = open();
  await choose(PDF);
  expect((await screen.findByRole("alert")).textContent).toBe("The PDF has no text layer.");
  expect(screen.getByRole("button", { name: "Choose a PDF" })).toBeTruthy();
});

test("a failed summary keeps the PDF, so it can be tried again", async () => {
  summary = () => refused("The spending limit is reached.", 402);
  const { user, choose } = open();
  await choose(PDF);
  await user.click(await screen.findByRole("button", { name: "Make my summary" }));
  expect((await screen.findByRole("alert")).textContent).toBe("The spending limit is reached.");
  summary = () => word();
  await user.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("link", { name: "Download the Word file" })).toBeTruthy();
});

test("a PDF can be dropped, and other files are refused before they are sent", async () => {
  const { main } = open();
  const drop = (file: File) =>
    fireEvent(main, createEvent.drop(main, { dataTransfer: { types: ["Files"], files: [file] } }));
  drop(new File(["x"], "notes.txt", { type: "text/plain" }));
  expect((await screen.findByRole("alert")).textContent).toMatch(/notes\.txt is not a PDF/);
  expect(sent).toEqual([]);
  drop(PDF);
  expect(await screen.findByRole("button", { name: "Make my summary" })).toBeTruthy();
});
