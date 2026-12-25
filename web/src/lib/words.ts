/** What the interface says about statuses, steps and checks, in one place. */
import { clauseName } from "./contracts";
import type { Answer, Status, Step, Verification } from "./types";

export type Tone = "good" | "partial" | "none";

export const STATUS: Record<Status, { label: string; tone: Tone }> = {
  answered: { label: "Answered", tone: "good" },
  partially_answered: { label: "Partly answered", tone: "partial" },
  insufficient_evidence: { label: "No answer found", tone: "none" },
  conflicting_evidence: { label: "The clauses disagree", tone: "partial" },
};

const ISSUE: Record<string, string> = {
  wrong_clause: "another clause answers this better",
  incomplete: "it left out a condition or exception",
  different_question: "it answered a different question",
  unsupported: "the quoted text did not support it",
};
const issue = (value: unknown) => ISSUE[text(value)] ?? text(value).replaceAll("_", " ");

const PATH: Record<Verification["path"], string> = {
  accepted: "This answer passed a second check against the clauses I found.",
  unverified: "The second check was unavailable, so this answer has not been double-checked.",
  agent_answered: "I looked further to find this answer, and it passed a second check.",
  agent_abstained: "I searched the contract again and still found no answer.",
  agent_rejected: "I found a possible answer, but it failed the second check, so I am not showing it.",
  agent_stopped: "I had to stop before I had an answer that passed my checks.",
};

/** How far to trust an answer: checked, unchecked, or replaced and why. */
export function trustNote(answer: Answer): { text: string; checked: boolean } | null {
  const check = answer.verification;
  if (!check) {
    if (answer.mode === "baseline")
      return { text: "This is the first answer only. It has not been double-checked.", checked: false };
    return null;
  }
  const first = check.first_verdict;
  const replaced =
    first && !first.accepted ? `My first answer was not good enough: ${issue(first.issue)}. ` : "";
  const outcome =
    check.path === "agent_rejected" && !check.agent_verdict
      ? "I found a possible answer, but could not double-check it, so I am not showing it."
      : PATH[check.path];
  return {
    text: replaced + outcome,
    checked: check.path === "accepted" || check.path === "agent_answered",
  };
}

const text = (value: unknown) => (typeof value === "string" ? value : "");
const quoted = (value: unknown) => `\u201c${text(value)}\u201d`;
const clause = (value: unknown) => clauseName(text(value)).toLowerCase();

const TOOL: Record<string, { doing: (d: Step["detail"]) => string; done: (d: Step["detail"]) => string }> = {
  search_clauses: {
    doing: (d) => `Reading what mentions ${quoted(d.query)}`,
    done: (d) => `Searched for ${quoted(d.query)}`,
  },
  read_clause: {
    doing: (d) => `Reading ${clause(d.clause_id)} closely`,
    done: (d) => `Read ${clause(d.clause_id)} in full`,
  },
  lookup_definition: {
    doing: (d) => `Reading how ${quoted(d.term)} is defined`,
    done: (d) => `Looked up the definition of ${quoted(d.term)}`,
  },
  follow_references: {
    doing: (d) => `Reading what ${clause(d.clause_id)} refers to`,
    done: (d) => `Followed the references in ${clause(d.clause_id)}`,
  },
};

export interface AskedHow {
  allContracts: boolean;
  firstAnswerOnly: boolean;
}

/** What is happening now, judged only from the last step that the server reported. */
export function workingLine(steps: Step[], asked: AskedHow): string {
  const last = steps.at(-1);
  if (!last) return asked.allContracts ? "Working out what to look up" : "Finding the right clauses";
  const d = last.detail;
  switch (last.kind) {
    case "plan":
      return d.plan ? "Looking it up in the contract register" : "Turning to the contracts themselves";
    case "retrieve":
      return `Reading ${count(d.clause_ids, "clause")} that could answer this`;
    case "generate":
      if (asked.firstAnswerOnly) return "Finishing up";
      return d.status === "insufficient_evidence" ? "Nothing certain yet" : "Double-checking the first answer";
    case "verify":
      return d.accepted ? "That holds up, finishing now" : "That was not good enough, looking again";
    case "escalate":
      return "Taking a closer look";
    case "tool":
      return d.error ? "Trying another way" : (TOOL[last.title]?.doing(d) ?? "Taking a closer look");
    case "submit":
      return d.passed ? "Going over what I found" : "Correcting a quote or number";
  }
}

/** One finished step for the full list, with an optional second line of detail. */
export function describeStep(step: Step): { title: string; note: string } {
  const d = step.detail;
  switch (step.kind) {
    case "plan":
      return {
        title: d.plan ? "Planned a lookup in the contract register" : "The register could not answer this",
        note: "",
      };
    case "retrieve":
      return { title: "Found the closest clauses", note: count(d.clause_ids, "clause") };
    case "generate":
      return { title: "Tried a first answer", note: STATUS[d.status as Status]?.label ?? "" };
    case "verify":
      return d.accepted
        ? { title: "Checked the answer against the clauses: it passed", note: "" }
        : {
            title: "Checked the answer against the clauses: it did not pass",
            note: sentence(`${issue(d.issue)}. ${text(d.reason)}`),
          };
    case "escalate":
      return d.why === "outside the register"
        ? { title: "Searched the contracts instead", note: "" }
        : { title: "Handed over to the research agent", note: sentence(issue(d.why)) };
    case "tool":
      return {
        title: TOOL[step.title]?.done(d) ?? step.title,
        note: text(d.error) || (step.title === "read_clause" ? "" : count(d.clause_ids, "clause")),
      };
    case "submit":
      return d.passed
        ? { title: "Settled on a result: its quotes and numbers match the contract", note: "" }
        : { title: "Drafted a result: a quote or number did not match", note: "Went back to fix it" };
  }
}

export const plural = (n: number, noun: string) => `${n} ${noun}${n === 1 ? "" : "s"}`;
export const seconds = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
export const dollars = (usd: number) =>
  usd > 0 && usd < 0.01 ? "Under $0.01" : `$${usd.toFixed(2)}`;
const count = (value: unknown, noun: string) => {
  const n = Array.isArray(value) ? value.length : 0;
  return n === 0 ? `no ${noun}s` : plural(n, noun);
};
const sentence = (s: string) => (s.charAt(0).toUpperCase() + s.slice(1)).trim();
