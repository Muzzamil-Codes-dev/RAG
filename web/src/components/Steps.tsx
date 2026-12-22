import type { ReactNode } from "react";
import { clauseName } from "../lib/contracts";
import type { Step } from "../lib/types";
import { describeStep } from "../lib/words";
import { Icon } from "./Icon";

interface Props {
  steps: Step[];
  running: boolean;
  onClause: (clauseId: string) => void;
  /** Time and cost, once they are known. */
  children?: ReactNode;
}

const MAX_LINKS = 6;

/** Everything that happened, for anyone who wants to look. */
export function Steps({ steps, running, onClause, children }: Props) {
  if (steps.length === 0) return null;
  return (
    <details className="steps">
      <summary>
        {running ? "What I have done so far" : "How I found this"}
        <Icon name="down" />
      </summary>
      <ol>
        {steps.map((step, i) => {
          const { title, note } = describeStep(step);
          const ids = Array.isArray(step.detail.clause_ids)
            ? (step.detail.clause_ids as string[])
            : [];
          return (
            <li key={i} data-failed={hasFailed(step)}>
              <p>{title}</p>
              {note && <p className="hint">{note}</p>}
              {ids.length > 0 && (
                <p className="clause-links">
                  {ids.slice(0, MAX_LINKS).map((id) => (
                    <button key={id} type="button" title={id} onClick={() => onClause(id)}>
                      {clauseName(id)}
                    </button>
                  ))}
                  {ids.length > MAX_LINKS && <span>and {ids.length - MAX_LINKS} more</span>}
                </p>
              )}
            </li>
          );
        })}
      </ol>
      {children}
    </details>
  );
}

const hasFailed = ({ kind, detail }: Step) =>
  (kind === "verify" && !detail.accepted) ||
  (kind === "submit" && !detail.passed) ||
  Boolean(detail.error);
