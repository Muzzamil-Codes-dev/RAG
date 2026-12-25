import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { Usage } from "../lib/types";
import { HealthPage } from "./HealthPage";

const week = (...totals: [total: number, failed: number][]) =>
  totals.map(([total, failed], i) => ({ date: `2026-12-${19 + i}`, total, failed }));

const busy: Usage = {
  days: 7,
  total: 30,
  outcomes: { answered: 21, partially_answered: 3, declined: 4, failed: 2 },
  saved: 6,
  latency_ms: { median: 4200, p95: 11800, measured: 22 },
  cost_usd: { total: 0.3, per_1000: 10 },
  by_day: week([4, 0], [0, 0], [6, 0], [3, 0], [9, 2], [1, 0], [7, 0]),
};
const quiet: Usage = {
  days: 7,
  total: 0,
  outcomes: { answered: 0, partially_answered: 0, declined: 0, failed: 0 },
  saved: 0,
  latency_ms: { median: null, p95: null, measured: 0 },
  cost_usd: { total: 0, per_1000: null },
  by_day: week([0, 0], [0, 0], [0, 0], [0, 0], [0, 0], [0, 0], [0, 0]),
};
const broken = (detail: string) => Response.json({ detail }, { status: 500 });

let sent: string[];
let release: () => Response;
let usage: (days: number) => Response | Promise<Response>;

beforeEach(() => {
  sent = [];
  usage = () => Response.json(busy);
  release = () =>
    Response.json({ baseline: "G0.2_dev", candidate: "A2_dev", questions: 90, verdict: "ship", checks: [] });
  vi.stubGlobal("fetch", async (url: string) => {
    sent.push(url);
    if (url === "/release-check") return release();
    return usage(Number(new URL(url, "http://x").searchParams.get("days")));
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const live = () => within(screen.getByRole("region", { name: "Questions asked" }));
const fact = (name: string | RegExp) =>
  screen.getByText(name, { selector: "dt" }).parentElement!.querySelector("dd")!.textContent;

test("live use is given in words and numbers", async () => {
  render(<HealthPage />);
  expect(await screen.findByText("30 questions")).toBeTruthy();
  for (const line of ["21 answered", "3 partly answered", "4 with no answer found", "2 failed"])
    expect(live().getByText(line)).toBeTruthy();
  expect(fact("Usual time to answer")).toBe("4.2 s");
  expect(fact(/^19 in 20 answers arrive within/)).toBe("11.8 s");
  expect(fact("Answers reused from earlier")).toBe("6");
  expect(fact("Spent in total")).toBe("$0.30");
  expect(fact("Cost for every 1,000 questions")).toBe("$10.00");
});

test("without questions the page explains itself and shows no made-up numbers", async () => {
  usage = () => Response.json(quiet);
  render(<HealthPage />);
  expect(await screen.findByText("No questions in the last 7 days")).toBeTruthy();
  expect(live().getByRole("link", { name: "Ask a question" }).getAttribute("href")).toBe("#/");
  expect(live().queryByRole("img")).toBeNull();
  expect(document.querySelector("dl")).toBeNull();
  expect(document.body.textContent).not.toMatch(/NaN|null|\$0|0 s|0 failed/);
});

test("with too few questions the slowest time is held back, and says why", async () => {
  usage = () =>
    Response.json({ ...busy, latency_ms: { median: 4200, p95: null, measured: 1 } });
  render(<HealthPage />);
  await screen.findByText("30 questions");
  expect(fact("Usual time to answer")).toBe("4.2 s");
  expect(fact(/^19 in 20 answers arrive within/)).toBe("Not enough yet");
  expect(screen.getByText("Needs 20 timed questions. There is 1 so far.")).toBeTruthy();
});

test("only saved answers means that nothing was timed", async () => {
  usage = () => Response.json({ ...busy, latency_ms: { median: null, p95: null, measured: 0 } });
  render(<HealthPage />);
  await screen.findByText("30 questions");
  expect(fact("Usual time to answer")).toBe("Not timed yet");
});

test("a small cost is not rounded down to nothing", async () => {
  usage = () => Response.json({ ...busy, cost_usd: { total: 0.004, per_1000: 0.13 } });
  render(<HealthPage />);
  await screen.findByText("30 questions");
  expect(fact("Spent in total")).toBe("Under $0.01");
});

test("when no cost is known, a total of zero is not shown as money", async () => {
  usage = () => Response.json({ ...busy, cost_usd: { total: 0, per_1000: null } });
  render(<HealthPage />);
  await screen.findByText("30 questions");
  expect(fact("Spent in total")).toBe("Not known");
  expect(fact("Cost for every 1,000 questions")).toBe("Not known");
});

test("the chart has a text version, and points out a day", async () => {
  render(<HealthPage />);
  const chart = await screen.findByRole("img", { name: /^Questions each day.*Busiest: .*23 Dec.*9 questions, 2 failed/ });
  expect(chart.children).toHaveLength(7);
  const rows = within(screen.getByRole("table", { name: "Questions each day" })).getAllByRole("row");
  expect(rows).toHaveLength(8);
  expect(rows[5]!.textContent).toMatch(/23 Dec92$/);
  fireEvent.pointerEnter(chart.children[2]!);
  expect(screen.getByText(/21 Dec: 6 questions$/)).toBeTruthy();
});

test("another period is asked for, and a late reply to the old one is ignored", async () => {
  let late!: (r: Response) => void;
  usage = (days) =>
    days === 30
      ? new Promise((resolve) => (late = resolve))
      : Response.json({ ...busy, days, total: days });
  render(<HealthPage />);
  const user = userEvent.setup();
  await screen.findByText("7 questions");
  await user.click(screen.getByRole("radio", { name: "30 days" }));
  await user.click(screen.getByRole("radio", { name: "90 days" }));
  expect(await screen.findByText("90 questions")).toBeTruthy();
  late(Response.json({ ...busy, days: 30, total: 30 }));
  await new Promise((r) => setTimeout(r));
  expect(screen.queryByText("30 questions")).toBeNull();
  expect(sent.filter((url) => url.startsWith("/usage"))).toEqual([
    "/usage?days=7", "/usage?days=30", "/usage?days=90",
  ]);
});

test("a failed request says so and can be tried again", async () => {
  usage = () => broken("The usage file could not be read.");
  render(<HealthPage />);
  const alert = await screen.findByText("The usage file could not be read.");
  expect(alert.closest('[role="alert"]')).toBeTruthy();
  usage = () => Response.json(busy);
  await userEvent.click(live().getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("30 questions")).toBeTruthy();
  expect(screen.queryByText("The usage file could not be read.")).toBeNull();
});

test("live use and the release check load on their own, so one can fail without the other", async () => {
  release = () => broken("The saved run could not be read.");
  const { unmount } = render(<HealthPage />);
  expect(await screen.findByText("The saved run could not be read.")).toBeTruthy();
  expect(await screen.findByText("30 questions")).toBeTruthy();
  unmount();
  release = () =>
    Response.json({ baseline: "a", candidate: "b", questions: 90, verdict: "ship", checks: [] });
  usage = () => broken("The usage file could not be read.");
  render(<HealthPage />);
  expect(await screen.findByText("The usage file could not be read.")).toBeTruthy();
  expect(await screen.findByText("Ready to ship")).toBeTruthy();
});
