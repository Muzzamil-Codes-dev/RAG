import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import type { Comparison, Evaluation } from "../lib/types";
import { EvaluationPage } from "./EvaluationPage";

const grades = { correct: 77, partially_correct: 5, incorrect: 8 };
const baseline: Evaluation["baseline"] = {
  run: "G0.2_dev", questions: 90, grades, cost_usd: 0.5557, latency_ms_mean: 1576,
  abstention: { precision: 0.72, recall: 1, absent: 13, false_abstentions: 4 },
};
const agent: Comparison = {
  run: "A1_dev", complete: false, questions: 40, grades_baseline: grades,
  grades_agent: { ...grades, correct: 80, incorrect: 5 }, wins: 4, losses: 1, mcnemar_p: 0.375,
  ci95: [-0.01, 0.08], escalated: 12, paths: {}, abstention_agent: { precision: null, recall: 1 },
  cost_usd: 0.5, changed: [{ question_id: "Q009", before: "partially_correct", after: "correct", path: "agent_answered" }],
};
const serve = (data: Evaluation) => vi.stubGlobal("fetch", async () => Response.json(data));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("without a run, it says that the agent has not been scored", async () => {
  serve({ baseline, agent: null });
  render(<EvaluationPage />);
  expect(await screen.findByText("77 of 90 correct")).toBeTruthy();
  expect(screen.getByText("The agent has not been scored yet")).toBeTruthy();
});

test("a partial result reports losses, chance and what is missing", async () => {
  serve({ baseline, agent });
  render(<EvaluationPage />);
  expect(await screen.findByText("4 newly correct, 1 no longer correct")).toBeTruthy();
  expect(screen.getByText(/could be chance/).textContent).toMatch(/preliminary.*incomplete/s);
  expect(screen.getByText("partially correct")).toBeTruthy();
});

test("an interval above zero does not hide that the result could be chance", async () => {
  serve({ baseline, agent: { ...agent, complete: true, losses: 0, mcnemar_p: 0.125, ci95: [0.01, 0.09] } });
  render(<EvaluationPage />);
  expect(await screen.findByText(/could be chance.*p = 0\.125/s)).toBeTruthy();
});

test("grades are given in words as well as colour", async () => {
  serve({ baseline, agent: null });
  render(<EvaluationPage />);
  for (const grade of ["77 correct", "5 partly correct", "8 incorrect"])
    expect(await screen.findByText(grade)).toBeTruthy();
});
