import { useEffect, useState } from "react";
import { contractDetail, contractName, findContract } from "../lib/contracts";
import type { Contract } from "../lib/types";
import { openTarget, unopened, type Target, type View } from "../lib/view";
import { Icon } from "./Icon";
import { PageImage } from "./PageImage";

interface Props {
  target: Target;
  contracts: Contract[];
  /** Given while an answer is on screen. Used where the contract sits below it. */
  onBack: (() => void) | undefined;
}

export function DocumentPane({ target, contracts, onBack }: Props) {
  const [view, setView] = useState<View | null>(null);

  useEffect(() => {
    let stale = false;
    openTarget(target)
      .catch(() => unopened(target))
      .then((next) => !stale && setView(next));
    return () => {
      stale = true;
    };
  }, [target]);

  if (!view) return <aside className="document" aria-label="Contract" aria-busy="true" />;
  const contract = findContract(contracts, view.contractId);
  const last = contract?.pages ?? view.page;
  const go = (page: number) => setView({ ...view, page });
  return (
    <aside className="document" aria-label="Contract">
      <header>
        <div>
          <h2>{contract ? contractName(contract) : view.contractId}</h2>
          {contract && <p>{contractDetail(contract)}</p>}
        </div>
        <div className="pager">
          <button
            type="button"
            className="round-button"
            aria-label="Previous page"
            disabled={view.page <= 1}
            onClick={() => go(view.page - 1)}
          >
            <Icon name="back" />
          </button>
          <span>
            Page {view.page} of {last}
          </span>
          <button
            type="button"
            className="round-button"
            aria-label="Next page"
            disabled={view.page >= last}
            onClick={() => go(view.page + 1)}
          >
            <Icon name="next" />
          </button>
        </div>
        {onBack && (
          <button type="button" className="soft-button to-answer" onClick={onBack}>
            Back to the answer
          </button>
        )}
      </header>
      {view.note && <p className="document-note">{view.note}</p>}
      <PageImage view={view} />
    </aside>
  );
}
