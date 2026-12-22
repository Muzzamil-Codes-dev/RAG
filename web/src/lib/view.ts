import { contractOf, getClause, getHighlights } from "./api";
import { clauseName } from "./contracts";
import type { Highlight } from "./types";

/** What the reader asked to see. */
export type Target =
  | { kind: "quote"; clause_id: string; quote: string }
  | { kind: "clause"; clause_id: string }
  | { kind: "contract"; contract_id: string };

/** The page to show for it, and what to mark there. */
export interface View {
  contractId: string;
  page: number;
  highlights: Highlight[];
  note: string;
}

export async function openTarget(target: Target): Promise<View> {
  if (target.kind === "contract")
    return { contractId: target.contract_id, page: 1, highlights: [], note: "" };
  const clause = await getClause(target.clause_id);
  const base = { contractId: contractOf(target.clause_id), page: clause.page_start };
  // A whole clause is found by its opening words. A quote is found exactly.
  const quote =
    target.kind === "quote" ? target.quote : clause.text.split(/\s+/).slice(0, 12).join(" ");
  const highlights = await getHighlights(target.clause_id, quote).catch(() => []);
  const first = highlights[0];
  if (first) return { ...base, page: first.page, highlights, note: "" };
  return {
    ...base,
    highlights: [],
    note: `${clauseName(target.clause_id)} is on this page, but its exact position could not be marked.`,
  };
}

export const unopened = (target: Target): View => ({
  contractId: target.kind === "contract" ? target.contract_id : contractOf(target.clause_id),
  page: 1,
  highlights: [],
  note: "This clause could not be opened, so the contract starts at page 1.",
});
