import type { Step } from "../lib/types";
import { describeStep } from "../lib/words";

interface Props {
  steps: Step[];
  running: boolean;
  onClause: (clauseId: string) => void;
}

const MAX_LINKS = 6;

export function Steps({ steps, running, onClause }: Props) {
  return (
    <details className="steps" open={running || undefined}>
      <summary>{running ? "Working" : `${steps.length} steps`}</summary>
      <ol aria-live={running ? "polite" : "off"}>
        {steps.map((step, i) => {
          const { title, note } = describeStep(step);
          const failed =
            (step.kind === "verify" && !step.detail.accepted) ||
            (step.kind === "submit" && !step.detail.passed) ||
            Boolean(step.detail.error);
          const ids = Array.isArray(step.detail.clause_ids)
            ? (step.detail.clause_ids as string[])
            : [];
          return (
            <li key={i} className={`${step.kind}${failed ? " failed" : ""}`}>
              <p>{title}</p>
              {note && <p className="note">{note}</p>}
              {ids.length > 0 && (
                <p className="links">
                  {ids.slice(0, MAX_LINKS).map((id) => (
                    <button key={id} type="button" onClick={() => onClause(id)}>
                      {id}
                    </button>
                  ))}
                  {ids.length > MAX_LINKS && <span>+{ids.length - MAX_LINKS} more</span>}
                </p>
              )}
            </li>
          );
        })}
        {running && (
          <li className="pending">
            <p>{steps.length === 0 ? "Reading the question" : "Thinking"}</p>
          </li>
        )}
      </ol>
    </details>
  );
}
