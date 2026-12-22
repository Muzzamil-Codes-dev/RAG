import type { Step } from "../lib/types";
import { workingLine, type AskedHow } from "../lib/words";

const LINES = 7;

interface Props {
  steps: Step[];
  asked: AskedHow;
  onStop: () => void;
}

/** One line about what is happening now. Each finished step marks a line on the small page. */
export function Working({ steps, asked, onStop }: Props) {
  const line = workingLine(steps, asked);
  const now = Math.min(steps.length, LINES - 1);
  return (
    <div className="working">
      <div className="mini-page" aria-hidden="true">
        {Array.from({ length: LINES }, (_, i) => (
          <i key={i} data-state={i < now ? "done" : i === now ? "now" : "next"} />
        ))}
      </div>
      <p role="status">
        <span key={line}>{line}</span>
      </p>
      <button type="button" className="soft-button" onClick={onStop}>
        Stop
      </button>
    </div>
  );
}
