import type { Answer, Portfolio } from "./types";

/** The register rows, when they are the answer. A baseline answer has no plan, so it stays text. */
export const registerTable = ({ portfolio }: Answer): Portfolio | null =>
  portfolio?.plan && portfolio.rows.length > 0 ? portfolio : null;

/** How many contracts match, or nothing when the question did not filter them. */
export function registerSummary({ plan, matching }: Portfolio): string {
  if (!plan?.filters.length) return "";
  if (matching.length === 0) return "No contract matches.";
  return `${matching.length} contract${matching.length === 1 ? " matches" : "s match"}.`;
}
