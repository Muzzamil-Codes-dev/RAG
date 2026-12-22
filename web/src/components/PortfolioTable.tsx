import type { Citation, Contract, Portfolio } from "../lib/types";

interface Props {
  portfolio: Portfolio;
  contracts: Contract[];
  onCitation: (citation: Citation) => void;
}

/** The register rows behind an answer: the contracts that match, then the others. */
export function PortfolioTable({ portfolio, contracts, onCitation }: Props) {
  const matches = new Set(portfolio.matching);
  const filtered = Boolean(portfolio.plan?.filters.length);
  const groups = [
    { name: "Match", rows: portfolio.rows.filter((r) => matches.has(r.contract_id)) },
    { name: "Others", rows: portfolio.rows.filter((r) => !matches.has(r.contract_id)) },
  ];
  const fields = new Set(portfolio.rows.map((r) => r.field));
  const parties = (id: string) => contracts.find((c) => c.contract_id === id)?.parties ?? "";
  return (
    <div className="register">
      {filtered && (
        <p className="answer-text">
          {matches.size === 0
            ? "No contract matches."
            : `${matches.size} contract${matches.size === 1 ? " matches" : "s match"}.`}
        </p>
      )}
      <table>
        {groups.map(
          ({ name, rows }) =>
            rows.length > 0 && (
              <tbody key={name}>
                {filtered && (
                  <tr>
                    <th scope="rowgroup" colSpan={2}>
                      {name}
                    </th>
                  </tr>
                )}
                {rows.map((r) => (
                  <tr key={`${r.contract_id} ${r.field}`}>
                    <th scope="row">
                      <code>{r.contract_id}</code>
                      <span>{parties(r.contract_id)}</span>
                    </th>
                    <td>
                      {fields.size > 1 && <span>{r.field.replaceAll("_", " ")}</span>}
                      {r.clause_id && r.quote ? (
                        <button type="button" onClick={() => onCitation(r)}>
                          {r.value}
                        </button>
                      ) : (
                        r.value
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
