import { useEffect, useRef, useState } from "react";
import { clauseLabel, contractOf, getClause, getHighlights, pageUrl } from "../lib/api";
import type { Contract, Highlight } from "../lib/types";

export type Target =
  | { kind: "quote"; clause_id: string; quote: string }
  | { kind: "clause"; clause_id: string }
  | { kind: "contract"; contract_id: string };

interface View {
  contractId: string;
  page: number;
  highlights: Highlight[];
  note: string;
}

export function DocumentPane({
  target,
  contracts,
}: {
  target: Target | null;
  contracts: Contract[];
}) {
  const [view, setView] = useState<View | null>(null);

  useEffect(() => {
    if (!target) return;
    let stale = false;
    resolve(target).then(
      (next) => !stale && setView(next),
      () =>
        !stale &&
        setView({
          contractId: target.kind === "contract" ? target.contract_id : contractOf(target.clause_id),
          page: 1,
          highlights: [],
          note: "This clause could not be opened, so the contract starts at page 1.",
        }),
    );
    return () => {
      stale = true;
    };
  }, [target]);

  if (!view)
    return (
      <aside className="document empty" aria-label="Contract">
        <p>Pick a contract to read it here. When an answer arrives, the clause behind it is highlighted.</p>
      </aside>
    );
  const contract = contracts.find((c) => c.contract_id === view.contractId);
  const last = contract?.pages ?? view.page;
  const go = (page: number) => setView({ ...view, page });
  return (
    <aside className="document" aria-label="Contract">
      <header>
        <div>
          <h2>{contract?.title ?? view.contractId}</h2>
          {contract?.parties && <p>{contract.parties}</p>}
        </div>
        <div className="pager">
          <button type="button" disabled={view.page <= 1} onClick={() => go(view.page - 1)}>
            Previous
          </button>
          <span>
            Page {view.page} of {last}
          </span>
          <button type="button" disabled={view.page >= last} onClick={() => go(view.page + 1)}>
            Next
          </button>
        </div>
      </header>
      {view.note && <p className="hint">{view.note}</p>}
      <PageImage view={view} />
    </aside>
  );
}

function PageImage({ view }: { view: View }) {
  const url = pageUrl(view.contractId, view.page);
  const [loaded, setLoaded] = useState("");
  const [failed, setFailed] = useState("");
  const scroller = useRef<HTMLDivElement>(null);
  const firstMark = useRef<HTMLElement>(null);
  const rects = view.highlights.find((h) => h.page === view.page)?.rects ?? [];

  useEffect(() => {
    // Scrolls the document only. scrollIntoView would move the whole window too.
    const box = scroller.current;
    const mark = firstMark.current;
    if (loaded !== url || !box) return;
    const offset = mark
      ? mark.getBoundingClientRect().top - box.getBoundingClientRect().top - box.clientHeight / 2
      : -box.scrollTop;
    box.scrollTop += offset;
  }, [loaded, url, view.highlights]);

  return (
    <div ref={scroller} className="page-scroll" tabIndex={0} aria-label={`Page ${view.page}`}>
      {failed === url ? (
        <p className="failure">This page could not be loaded.</p>
      ) : (
        <div className="page" data-loading={loaded !== url}>
          <img
            src={url}
            alt={`${view.contractId}, page ${view.page}`}
            onLoad={() => setLoaded(url)}
            onError={() => setFailed(url)}
          />
          {loaded === url &&
            rects.map(([x0, y0, x1, y1], i) => (
              <mark
                key={i}
                ref={i === 0 ? firstMark : undefined}
                aria-hidden="true"
                style={{
                  left: `${x0 * 100}%`,
                  top: `${y0 * 100}%`,
                  width: `${(x1 - x0) * 100}%`,
                  height: `${(y1 - y0) * 100}%`,
                }}
              />
            ))}
        </div>
      )}
    </div>
  );
}

async function resolve(target: Target): Promise<View> {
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
    note: `Clause ${clauseLabel(target.clause_id)} is on this page, but its exact position could not be marked.`,
  };
}
