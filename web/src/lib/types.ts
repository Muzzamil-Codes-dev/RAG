/** Shapes returned by the API (src/contract_intel/api/schemas.py). */

export type Status =
  | "answered"
  | "partially_answered"
  | "insufficient_evidence"
  | "conflicting_evidence";

export interface Citation {
  clause_id: string;
  quote: string;
}

export interface Claim {
  text: string;
  citations: Citation[];
}

export type StepKind =
  | "plan"
  | "retrieve"
  | "generate"
  | "verify"
  | "escalate"
  | "tool"
  | "submit";

export interface Step {
  kind: StepKind;
  title: string;
  detail: Record<string, unknown>;
}

export interface Verdict {
  accepted: boolean;
  issue: string;
  reason: string;
  better_clause_ids: string[];
}

export interface Verification {
  path:
    | "accepted"
    | "unverified"
    | "agent_answered"
    | "agent_abstained"
    | "agent_rejected"
    | "agent_stopped";
  first_verdict: Verdict | null;
  agent_verdict: Verdict | null;
  agent_turns: number;
  agent_stopped: string | null;
}

/** Register rows behind an answer about all contracts. */
export interface Portfolio {
  /** Absent from the baseline, which has no plan and no list of matches. */
  plan: { filters: unknown[] } | null;
  matching: string[];
  rows: {
    contract_id: string;
    field: string;
    value: string;
    clause_id: string;
    quote: string;
  }[];
}

/** An answer whose quotes and numbers match, sent before the second check has finished. */
export interface FirstAnswer {
  status: Status;
  answer: string;
  claims: Claim[];
  missing_information: string;
  route: "single" | "comparison" | "portfolio";
  clause_headings: Record<string, string>;
}

export interface Answer extends FirstAnswer {
  portfolio: Portfolio | null;
  closest_clauses: string[];
  latency_ms: number;
  cost_usd: number;
  mode: "baseline" | "adaptive";
  verification: Verification | null;
  steps: Step[];
  /** When this answer was saved, if the same question was answered before. */
  saved_at: string | null;
}

export interface Contract {
  contract_id: string;
  title: string;
  contract_type: string;
  parties: string;
  pages: number;
  uploaded: boolean;
}

export interface Clause {
  clause_id: string;
  heading: string;
  page_start: number;
  page_end: number;
  text: string;
}

export interface Highlight {
  page: number;
  rects: [number, number, number, number][];
}

export interface Health {
  status: "ok" | "degraded";
  error?: string;
  agent_enabled?: boolean;
  api_key_set?: boolean;
  budget?: { spent_usd: number; limit_usd: number } | null;
}

export interface Grades {
  correct: number;
  partially_correct: number;
  incorrect: number;
}

export interface Evaluation {
  baseline: {
    run: string;
    questions: number;
    grades: Grades;
    cost_usd: number;
    latency_ms_mean: number;
    abstention: { precision: number; recall: number; absent: number; false_abstentions: number };
  } | null;
  agent: Comparison | null;
}

/** evaluation/results/A2_dev/comparison.json, written by scripts/agent_eval.py. */
export interface Comparison {
  run: string;
  complete: boolean;
  questions: number;
  grades_baseline: Grades;
  grades_agent: Grades;
  wins: number;
  losses: number;
  mcnemar_p: number;
  ci95: [number, number];
  escalated: number;
  paths: Record<string, number>;
  abstention_agent: { precision: number | null; recall: number | null };
  cost_usd: number;
  changed: { question_id: string; before: string; after: string; path: string }[];
}

/** Live use over the last `days`. A null was not measured, or on too few questions to say. */
export interface Usage {
  days: number;
  total: number;
  outcomes: { answered: number; partially_answered: number; declined: number; failed: number };
  /** Answers that were saved earlier and shown again. */
  saved: number;
  /** Without saved answers. */
  latency_ms: { median: number | null; p95: number | null; measured: number };
  /** Known costs only. `per_1000` is null when none is known. */
  cost_usd: { total: number; per_1000: number | null };
  /** Every day in UTC, oldest first. */
  by_day: { date: string; total: number; failed: number }[];
}

/** One measure of two saved runs. A null was not recorded in that run. */
export interface ReleaseCheckItem {
  name: string;
  label: string;
  baseline: number | null;
  candidate: number | null;
  limit: string;
  unit: "questions" | "usd" | "ms";
  status: "pass" | "fail" | "not_measured";
  reason: string;
}

export interface ReleaseCheck {
  baseline: string;
  candidate: string;
  questions: number;
  verdict: "ship" | "dont_ship" | "not_enough_data";
  checks: ReleaseCheckItem[];
}
