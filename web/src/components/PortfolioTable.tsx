import { contractDetail, findContract, nameOf } from "../lib/contracts";
import { registerSummary } from "../lib/portfolio";
import type { Citation, Contract, Portfolio } from "../lib/types";

interface Props {
  portfolio: Portfolio;
  contracts: Contract[];
  onCitation: (citation: Citation) => void;
}

/** The register rows behind an answer: the contracts that match, then the others. */
export function PortfolioTable({ portfolio, contracts, onCitation }: Props) {
  const matches = new Set(portfolio.matching);
  const summary = registerSummary(portfolio);
  const groups = [
    { name: "These match", rows: portfolio.rows.filter((r) => matches.has(r.contract_id)) },
    { name: "The others", rows: portfolio.rows.filter((r) => !matches.has(r.contract_id)) },
  ];
  const fields = new Set(portfolio.rows.map((r) => r.field));
  const detail = (id: string) => {
    const contract = findContract(contracts, id);
    return contract ? contractDetail(contract) : "";
  };
  return (
    <div className="register">
      {summary && <p className="answer-text">{summary}</p>}
      <table>
        <caption className="sr-only">What each contract says. Open a value to see its clause.</caption>
        {groups.map(
          ({ name, rows }) =>
            rows.length > 0 && (
              <tbody key={name}>
                {summary && (
                  <tr>
                    <th scope="rowgroup" colSpan={2}>
                      {name}
                    </th>
                  </tr>
                )}
                {rows.map((r) => (
                  <tr key={`${r.contract_id} ${r.field}`}>
                    <th scope="row">
                      {nameOf(contracts, r.contract_id)}
                      <small>{detail(r.contract_id)}</small>
                    </th>
                    <td>
                      {fields.size > 1 && <small>{r.field.replaceAll("_", " ")}</small>}
                      {r.clause_id && r.quote ? (
                        <button type="button" onClick={() => onCitation(r)}>
                          {r.value}
                        </button>
                      ) : (
                        <span className="hint">{r.value === "unknown" ? "Not found" : r.value}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            ),
        )}
      </table>
    </div>
  );
}
