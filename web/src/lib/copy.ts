import { contractOf } from "./api";
import { clauseName, nameOf } from "./contracts";
import type { Answer, Contract } from "./types";
import { registerSummary, registerTable } from "./portfolio";

/** The answer with its sources, as plain text for an email or a note. */
export function answerAsText(question: string, answer: Answer, contracts: Contract[]): string {
  const source = (id: string) => `${nameOf(contracts, contractOf(id))}, ${clauseName(id)}`;
  const table = registerTable(answer);
  if (table)
    return [
      question,
      registerSummary(table),
      table.rows.map((r) => `${nameOf(contracts, r.contract_id)}: ${r.value}`).join("\n"),
    ]
      .filter(Boolean)
      .join("\n\n");
  const quotes = answer.claims
    .flatMap((claim) => claim.citations)
    .map((c) => `\u201c${c.quote}\u201d\n${source(c.clause_id)}`);
  const missing = answer.missing_information && `Not found: ${answer.missing_information}`;
  return [question, answer.answer, missing, ...quotes].filter(Boolean).join("\n\n");
}
