/** What the interface says about statuses, steps and verdicts, in one place. */
import type { Status, Step, Verification } from "./types";

export const STATUS: Record<Status, { label: string; tone: "good" | "partial" | "none" }> = {
  answered: { label: "Answered", tone: "good" },
  partially_answered: { label: "Partly answered", tone: "partial" },
  insufficient_evidence: { label: "No answer found", tone: "none" },
  conflicting_evidence: { label: "Clauses conflict", tone: "partial" },
};

export const ISSUE: Record<string, string> = {
  none: "No problems found",
  wrong_clause: "Another clause answers this better",
  incomplete: "A condition or exception was left out",
  different_question: "It answered a different question",
  unsupported: "The cited text does not support it",
};

export const PATH: Record<Verification["path"], string> = {
  accepted: "The first answer passed a check against all the evidence.",
  unverified: "The checker was unavailable, so this answer was not double-checked.",
  agent_answered: "The first attempt was not good enough. The research agent found this answer, and it passed the check.",
  agent_abstained: "The research agent looked further and also found no answer.",
  agent_rejected: "The research agent proposed an answer, but it failed the check, so it is not shown.",
  agent_stopped: "The research agent stopped before it had an answer that passes the checks.",
};

const TOOL: Record<string, string> = {
  search_clauses: "Searched for",
  read_clause: "Read clause",
  lookup_definition: "Looked up the definition of",
  follow_references: "Followed references in",
};

const text = (value: unknown) => (typeof value === "string" ? value : "");

/** One line for a step, and an optional second line of detail. */
export function describeStep(step: Step): { title: string; note: string } {
  const d = step.detail;
  switch (step.kind) {
    case "retrieve":
      return { title: step.title, note: count(d.clause_ids, "clause") };
    case "generate":
      return { title: step.title, note: STATUS[d.status as Status]?.label ?? "" };
    case "verify":
      return {
        title: d.accepted ? "Checked against all the evidence: accepted" : "Checked: rejected",
        note: d.accepted ? "" : `${ISSUE[text(d.issue)] ?? text(d.issue)}. ${text(d.reason)}`,
      };
    case "tool": {
      const subject = text(d.query) || text(d.term) || text(d.clause_id);
      const quoted = d.query || d.term ? `\u201c${subject}\u201d` : subject;
      return {
        title: `${TOOL[step.title] ?? step.title} ${quoted}`.trim(),
        note: text(d.error) || count(d.clause_ids, "clause"),
      };
    }
    case "submit":
      return {
        title: d.passed ? "Proposed an answer: quotes and numbers check out" : "Proposed an answer: failed the quote and number checks",
        note: d.passed ? "" : "Sent back to the agent to fix",
      };
    case "escalate":
      return { title: step.title, note: ISSUE[text(d.why)] ?? capitalise(text(d.why)) };
    default:
      return { title: step.title, note: "" };
  }
}

const count = (value: unknown, noun: string) => {
  const n = Array.isArray(value) ? value.length : 0;
  return n === 0 ? `No ${noun}s found` : `${n} ${noun}${n === 1 ? "" : "s"}`;
};
const capitalise = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
