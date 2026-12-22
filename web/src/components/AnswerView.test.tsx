import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";
import type { Answer, Contract, Verification } from "../lib/types";
import { AnswerView } from "./AnswerView";

const CONTRACTS: Contract[] = ["C001", "C002"].map((id) => ({
  contract_id: id, title: "Supply", contract_type: "supply", parties: `${id} Ltd; Bolt Inc.`, pages: 3, uploaded: false,
}));
const VERIFICATION: Verification = {
  path: "agent_answered", agent_verdict: null, agent_turns: 3, agent_stopped: null,
  first_verdict: { accepted: false, issue: "wrong_clause", reason: "See 2.", better_clause_ids: [] },
};
const ANSWER: Answer = {
  status: "answered", answer: "Sixty days.", missing_information: "", route: "single",
  claims: [{ text: "Sixty days.", citations: [{ clause_id: "C001:2", quote: "sixty (60) days" }] }],
  portfolio: null, closest_clauses: [], clause_headings: { "C001:2": "2. TERM" }, latency_ms: 1200, cost_usd: 0.01,
  mode: "adaptive", steps: [], verification: VERIFICATION, saved_at: null,
};
const NOTHING: Answer = {
  ...ANSWER, status: "insufficient_evidence", answer: "", claims: [], missing_information: "No notice period is stated.",
  closest_clauses: ["C001:Article5(1)"], clause_headings: { "C001:Article5(1)": "Article 5 Term and Termination > 1)" },
};

afterEach(cleanup);

function show(answer: Answer) {
  const calls = { onCitation: vi.fn(), onClause: vi.fn(), onAskAnother: vi.fn(), onCheckAgain: vi.fn(), onStop: vi.fn() };
  const user = userEvent.setup(); // Also provides a clipboard.
  render(<AnswerView question="How long?" answer={answer} result={answer} contracts={CONTRACTS} selected={null} {...calls} />);
  return { ...calls, user };
}

test("an answer shows why the first one was replaced and opens its source", async () => {
  const { user, onCitation } = show(ANSWER);
  expect(screen.getAllByText("Sixty days.")).toHaveLength(1); // the claim is not repeated
  expect(screen.getByText(/first answer was not good enough: another clause answers this better/)).toBeTruthy();
  expect(screen.getByText("Clause 2: Term")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: /sixty \(60\) days/ }));
  expect(onCitation).toHaveBeenCalledWith({ clause_id: "C001:2", quote: "sixty (60) days" });
});

test("the answer is copied with its source", async () => {
  const { user } = show(ANSWER);
  await user.click(screen.getByRole("button", { name: "Copy answer" }));
  expect(await screen.findByText("Copied")).toBeTruthy();
  expect(await navigator.clipboard.readText()).toBe(
    "How long?\n\nSixty days.\n\n\u201csixty (60) days\u201d\nC001 Ltd and Bolt Inc., Clause 2",
  );
});

test("an unchecked answer says so", () => {
  show({ ...ANSWER, verification: { ...VERIFICATION, path: "unverified", first_verdict: null } });
  expect(screen.getByText(/has not been double-checked/)).toBeTruthy();
  cleanup();
  show({ ...ANSWER, mode: "baseline", verification: null });
  expect(screen.getByText(/has not been double-checked/)).toBeTruthy();
});

test("finding nothing explains itself and offers the closest clauses", async () => {
  const { user, onClause } = show({ ...NOTHING, verification: { ...VERIFICATION, path: "agent_abstained", first_verdict: null } });
  expect(screen.getByText("No answer found")).toBeTruthy();
  expect(screen.getByText("No notice period is stated.")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Article 5(1): Term and Termination" }));
  expect(onClause).toHaveBeenCalledWith("C001:Article5(1)");
});

test("a withheld answer says whether it failed the check or could not be checked", () => {
  const rejected = { ...VERIFICATION, path: "agent_rejected" as const, first_verdict: null };
  show({ ...NOTHING, verification: { ...rejected, agent_verdict: VERIFICATION.first_verdict } });
  expect(screen.getByText(/failed the second check, so I am not showing it/)).toBeTruthy();
  cleanup();
  show({ ...NOTHING, verification: rejected });
  expect(screen.getByText(/could not double-check it, so I am not showing it/)).toBeTruthy();
});

test("a portfolio answer is a table whose values open their source", async () => {
  const row = { field: "governing_law", clause_id: "C001:9", quote: "laws of Delaware" };
  const portfolio = {
    plan: { filters: [{}] },
    matching: ["C001"],
    rows: [
      { ...row, contract_id: "C001", value: "Delaware" },
      { ...row, contract_id: "C002", value: "unknown", clause_id: "", quote: "" },
    ],
  };
  const answer = { ...ANSWER, answer: "1 contract(s) match", route: "portfolio" as const, portfolio, verification: null };
  const { user, onCitation } = show(answer);
  expect(screen.getByText("1 contract matches.")).toBeTruthy();
  expect(screen.queryByText("1 contract(s) match")).toBeNull();
  await user.click(screen.getByRole("button", { name: "Delaware" }));
  expect(onCitation).toHaveBeenCalledWith(expect.objectContaining({ clause_id: "C001:9" }));
  expect(screen.getByText("Not found").closest("button")).toBeNull();

  cleanup();
  show({ ...answer, portfolio: { ...portfolio, plan: null, matching: [] } });
  expect(screen.getByText("1 contract(s) match")).toBeTruthy();
  expect(screen.queryByText("No contract matches.")).toBeNull();
});

test("only a saved answer says that it is saved, and it can be checked again", async () => {
  show(ANSWER);
  expect(screen.queryByText(/saved answer/)).toBeNull();
  expect(screen.queryByRole("button", { name: "Check again" })).toBeNull();
  cleanup();
  const { user, onCheckAgain } = show({ ...ANSWER, saved_at: "2026-12-22T10:00:00+00:00" });
  expect(screen.getByText(/I answered this before, so this is the saved answer\./)).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Check again" }));
  expect(onCheckAgain).toHaveBeenCalledOnce();
});
