import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { ReleaseCheck as Release, ReleaseCheckItem } from "../lib/types";
import { ReleaseCheck } from "./ReleaseCheck";

const correct: ReleaseCheckItem = {
  name: "correct_answers", label: "Correct answers", baseline: 77, candidate: 81,
  limit: "No more than 1 fewer", unit: "questions", status: "pass", reason: "4 more correct answers.",
};
const cost: ReleaseCheckItem = {
  name: "average_cost", label: "Average cost per question", baseline: 0.0062, candidate: 0.0151,
  limit: "At most 2 times the baseline", unit: "usd", status: "fail", reason: "2.4 times the baseline.",
};
const time: ReleaseCheckItem = {
  name: "p95_time", label: "p95 time", baseline: 2600, candidate: null,
  limit: "At most 1.5 times the baseline", unit: "ms", status: "not_measured",
  reason: "The candidate run did not record this.",
};
const release = (verdict: Release["verdict"], ...checks: ReleaseCheckItem[]): Release => ({
  baseline: "G0.2_dev", candidate: "A2_dev", questions: 90, verdict, checks,
});

let reply: () => Response;
beforeEach(() => vi.stubGlobal("fetch", async () => reply()));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const show = (data: Release) => {
  reply = () => Response.json(data);
  render(<ReleaseCheck />);
};
const check = async (name: string) => within((await screen.findByRole("heading", { name })).closest("li")!);

test("a version that passed everything is ready", async () => {
  show(release("ship", correct));
  expect(await screen.findByText("Ready to ship")).toBeTruthy();
  expect(screen.getByText("Every check passed.")).toBeTruthy();
  expect(screen.getByText(/A2_dev.*G0\.2_dev.*same 90 questions/)).toBeTruthy();
});

test("a failed check means not ready, and what was not measured is still named", async () => {
  show(release("dont_ship", correct, cost, time));
  expect(await screen.findByText("Not ready to ship")).toBeTruthy();
  expect(screen.getByText("1 check did not pass, and 1 was not measured.")).toBeTruthy();
});

test("a missing measurement is never a pass", async () => {
  show(release("not_enough_data", correct, time));
  expect(await screen.findByText("Not enough data to say")).toBeTruthy();
  expect(screen.getByText("Nothing failed, but 1 check was not measured, so this is not a pass.")).toBeTruthy();
  expect(screen.queryByText("Ready to ship")).toBeNull();
});

test("each check gives its reason, both values and the limit", async () => {
  show(release("dont_ship", correct, cost, time));
  const first = await check("Correct answers");
  for (const text of ["4 more correct answers.", "77", "81", "No more than 1 fewer"])
    expect(first.getByText(text)).toBeTruthy();
  const second = await check("Average cost per question");
  expect(second.getByText("$0.0062")).toBeTruthy();
  expect(second.getByText("$0.0151")).toBeTruthy();
  const third = await check("19 in 20 answers arrive within");
  expect(third.getByText("2.6 s")).toBeTruthy();
  expect(third.getByText("No value")).toBeTruthy();
  expect(document.body.textContent).not.toMatch(/NaN|null/);
});

test("pass, fail and not measured are told apart by words and shape, not only colour", async () => {
  show(release("dont_ship", correct, cost, time));
  const shapes = new Set<string>();
  for (const [name, word] of [
    ["Correct answers", "Passed"],
    ["Average cost per question", "Did not pass"],
    ["19 in 20 answers arrive within", "Not measured"],
  ] as const) {
    const badge = (await check(name)).getByText(word);
    shapes.add(badge.querySelector("svg path")!.getAttribute("d")!);
  }
  expect(shapes.size).toBe(3);
  expect(screen.getByText("Not ready to ship").parentElement!.querySelector("svg")).toBeTruthy();
});

test("a failed request says so, shows no verdict, and can be tried again", async () => {
  reply = () => Response.json({ detail: "The saved run could not be read." }, { status: 503 });
  render(<ReleaseCheck />);
  expect((await screen.findByRole("alert")).textContent).toMatch("The saved run could not be read.");
  expect(screen.queryByText(/to ship|to say/)).toBeNull();
  reply = () => Response.json(release("ship", correct));
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("Ready to ship")).toBeTruthy();
});
