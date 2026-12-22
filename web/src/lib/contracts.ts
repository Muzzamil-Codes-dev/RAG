/** Names a person would use for contracts and clauses. IDs stay available as secondary detail. */
import { clauseLabel } from "./api";
import type { Contract } from "./types";

export const contractTitle = (c: Contract) => c.title.replace(/\s*;\s*/g, " and ");

/** The parties, which tell contracts apart: many of them share the title "Supply Agreement". */
export function contractName(c: Contract): string {
  const parties = c.parties === "unknown" ? [] : c.parties.split(";").map((p) => p.trim());
  return parties.filter(Boolean).join(" and ") || contractTitle(c);
}

/** The line under the name. */
export function contractDetail(c: Contract): string {
  const title = contractTitle(c);
  const size = `${c.pages} ${c.pages === 1 ? "page" : "pages"} · ${c.contract_id}`;
  // The short part stays on one line.
  const rest = size.replaceAll(" ", "\u00a0");
  return contractName(c) === title ? rest : `${title} · ${rest}`;
}

export const findContract = (contracts: Contract[], id: string) =>
  contracts.find((c) => c.contract_id === id);

export const nameOf = (contracts: Contract[], id: string) => {
  const contract = findContract(contracts, id);
  return contract ? contractName(contract) : id;
};

/** "C009:3(a)" is "Clause 3(a)", "C002:Article5(1)" is "Article 5(1)". */
export function clauseName(clauseId: string): string {
  const label = clauseLabel(clauseId);
  const paragraph = /^p0*(\d+)$/.exec(label);
  if (paragraph) return `Unnumbered paragraph ${paragraph[1]}`;
  if (/^\d/.test(label)) return `Clause ${label}`;
  return label.replace(/([a-z])([\dA-Z])/g, "$1 $2").replaceAll("/", ", ");
}

/** The last worded part of a heading path: "10. INDEMNITY > 10.3 LIMITATION" is "Limitation". */
export function clauseTopic(heading = ""): string {
  const worded = heading.split(" > ").filter((part) => /[a-z]{3}/i.test(part));
  const topic = (worded.at(-1) ?? "").replace(/^(article|section|clause)?\s*[\d.()]+\s*/i, "");
  const shouted = topic === topic.toUpperCase();
  return shouted ? topic.charAt(0) + topic.slice(1).toLowerCase() : topic;
}
