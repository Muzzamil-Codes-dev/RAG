import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";
import type { Answer, Contract } from "../lib/types";
import { AnswerView } from "./AnswerView";
import { QuestionForm } from "./QuestionForm";

const CONTRACTS: Contract[] = ["C001", "C002"].map((id) => ({
  contract_id: id, title: "Supply", contract_type: "supply", parties: "", pages: 3, uploaded: false,
}));
const ANSWER: Answer = {
  status: "answered", answer: "Sixty days.", missing_information: "", route: "single",
  claims: [{ text: "Sixty days.", citations: [{ clause_id: "C001:2", quote: "sixty (60) days" }] }],
  portfolio: null, closest_clauses: [], clause_headings: { "C001:2": "Term" }, latency_ms: 1200, cost_usd: 0.01,
  mode: "adaptive", steps: [],
  verification: {
    path: "agent_answered", agent_verdict: null, agent_turns: 3, agent_stopped: null,
    first_verdict: { accepted: false, issue: "wrong_clause", reason: "See 2.", better_clause_ids: [] },
  },
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function form() {
  const calls = { onAsk: vi.fn(), onStop: vi.fn(), onOpenContract: vi.fn(), onUploaded: vi.fn() };
  render(<QuestionForm contracts={CONTRACTS} running={false} disabled={false} {...calls} />);
  return { ...calls, user: userEvent.setup() };
}

test("a question needs a contract, and Enter sends it", async () => {
  const { user, onAsk } = form();
  await user.type(screen.getByLabelText("Question"), "How long?{Enter}");
  expect(onAsk).not.toHaveBeenCalled();
  await user.selectOptions(screen.getByLabelText("Contract"), "C001");
  await user.type(screen.getByLabelText("Question"), "{Enter}");
  expect(onAsk).toHaveBeenCalledWith({ text: "How long?", contractIds: ["C001"] }, "adaptive");
});

test("comparing a contract with itself is not allowed", async () => {
  const { user, onAsk } = form();
  await user.click(screen.getByLabelText("Compare two"));
  await user.selectOptions(screen.getByLabelText("First contract"), "C001");
  await user.selectOptions(screen.getByLabelText("Second contract"), "C001");
  await user.type(screen.getByLabelText("Question"), "Which is longer?{Enter}");
  expect(screen.getByText(/two different contracts/)).toBeTruthy();
  expect(onAsk).not.toHaveBeenCalled();
});

test("all contracts sends no IDs, and the agent can be turned off", async () => {
  const { user, onAsk } = form();
  await user.click(screen.getByLabelText("All contracts"));
  await user.click(screen.getByLabelText(/no agent/));
  await user.type(screen.getByLabelText("Question"), "Which renew?{Enter}");
  expect(onAsk).toHaveBeenCalledWith({ text: "Which renew?", contractIds: [] }, "baseline");
});

test("a refused upload says why; an accepted one is selected", async () => {
  const { user, onUploaded, onOpenContract } = form();
  const pdf = new File(["%PDF"], "a.pdf", { type: "application/pdf" });
  const input = screen.getByLabelText("Contract PDF");
  vi.stubGlobal("fetch", async () => Response.json({ detail: "No text layer." }, { status: 422 }));
  await user.upload(input, pdf);
  expect((await screen.findByRole("alert")).textContent).toBe("No text layer.");
  const contract = { ...CONTRACTS[0], contract_id: "U001", uploaded: true };
  vi.stubGlobal("fetch", async () => Response.json(contract, { status: 201 }));
  await user.upload(input, pdf);
  await vi.waitFor(() => expect(onUploaded).toHaveBeenCalledWith(contract));
  expect(onOpenContract).toHaveBeenCalledWith("U001");
  expect(screen.queryByRole("alert")).toBeNull();
});

test("an answer shows why the first one was replaced and opens its source", async () => {
  const onCitation = vi.fn();
  render(<AnswerView answer={ANSWER} contracts={CONTRACTS} selected={null} onCitation={onCitation} onClause={vi.fn()} />);
  expect(screen.getAllByText("Sixty days.")).toHaveLength(1); // the claim is not repeated
  expect(screen.getByText(/Another clause answers this better/)).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: /sixty \(60\) days/ }));
  expect(onCitation).toHaveBeenCalledWith({ clause_id: "C001:2", quote: "sixty (60) days" });
});

test("a portfolio answer is a table whose values open their source", async () => {
  const onCitation = vi.fn();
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
  render(<AnswerView answer={answer} contracts={CONTRACTS} selected={null} onCitation={onCitation} onClause={vi.fn()} />);
  expect(screen.getByText("1 contract matches.")).toBeTruthy();
  expect(screen.queryByText("1 contract(s) match")).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: "Delaware" }));
  expect(onCitation).toHaveBeenCalledWith(expect.objectContaining({ clause_id: "C001:9" }));
  expect(screen.queryByRole("button", { name: "unknown" })).toBeNull();

  cleanup();
  const baseline = { ...answer, portfolio: { ...portfolio, plan: null, matching: [] } };
  render(<AnswerView answer={baseline} contracts={CONTRACTS} selected={null} onCitation={onCitation} onClause={vi.fn()} />);
  expect(screen.getByText("1 contract(s) match")).toBeTruthy();
  expect(screen.queryByText("No contract matches.")).toBeNull();
});
