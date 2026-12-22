import { useEffect, useState, type KeyboardEvent } from "react";
import { samples as SAMPLES } from "../examples.json";
import { nameOf } from "../lib/contracts";
import type { Contract } from "../lib/types";
import { useSwipe, type Step } from "../lib/useSwipe";
import { openTarget, type View } from "../lib/view";
import type { Example } from "./Examples";
import { Icon } from "./Icon";
import { PageImage } from "./PageImage";

/** An example with the clause behind it. The place on the page still comes from the server. */
interface Sample extends Example {
  question_id: string;
  view: View;
}

const LEAVING_MS = 320; // As long as the .sample-paper[data-leaving] transition.

/** Real pages with their marked clause, without any that cannot be opened. */
async function openSamples(): Promise<Sample[]> {
  const opened = await Promise.all(
    SAMPLES.map(async (sample) => {
      const { clause_id, quote } = sample;
      const view = await openTarget({ kind: "quote", clause_id, quote }).catch(() => null);
      return view && view.highlights.length > 0 ? [{ ...sample, view }] : [];
    }),
  );
  return opened.flat();
}

interface Props {
  contracts: Contract[];
  onTry: (example: Example) => void;
}

/** Shows what an answer looks like, as a small pile of real pages to leaf through. */
export function SamplePage({ contracts, onTry }: Props) {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [frontId, setFrontId] = useState("");
  const [leaving, setLeaving] = useState<{ id: string; step: Step } | null>(null);
  const count = samples.length;
  const front = Math.max(0, samples.findIndex((s) => s.question_id === frontId));
  const current = samples[front];

  useEffect(() => {
    let stale = false;
    void openSamples().then((next) => !stale && setSamples(next));
    return () => {
      stale = true;
    };
  }, []);

  // The next page is in front at once. This only lets the old one fly off before it rejoins the pile.
  useEffect(() => {
    if (!leaving) return;
    const timer = setTimeout(() => setLeaving(null), LEAVING_MS);
    return () => clearTimeout(timer);
  }, [leaving]);

  const move = (step: Step) => {
    if (!current || count < 2) return;
    setLeaving({ id: current.question_id, step });
    setFrontId(samples[(front + step + count) % count]!.question_id);
  };
  const { ref, offset, handlers } = useSwipe<HTMLDivElement>(move, count > 1);

  if (!current) return null;

  const onKeyDown = (e: KeyboardEvent) => {
    // With a modifier the arrows belong to the browser: Alt and Left goes back.
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    move(e.key === "ArrowRight" ? 1 : -1);
  };
  // Dragging right brings back the previous page, so that is the one to show underneath.
  const under: Step = offset !== null && offset > 0 ? -1 : 1;
  const drop = (id: string) => setSamples((all) => all.filter((s) => s.question_id !== id));

  return (
    <aside className="sample" aria-label="Examples from real contracts" onKeyDown={onKeyDown}>
      <div
        ref={ref}
        className="sample-pile"
        role="group"
        aria-label="Contract pages. Use the left and right arrow keys to change the page."
        tabIndex={0}
        data-held={offset !== null}
        {...handlers}
      >
        {samples.map(({ question_id: id, view }, i) => {
          const depth = ((i - front) * under + count) % count;
          return (
            <div
              key={id}
              className="sample-paper"
              data-depth={Math.min(depth, 3)}
              data-leaving={leaving?.id === id ? (leaving.step === 1 ? "left" : "right") : undefined}
              // Only pictures here. The pile takes the pointer and the focus for all of them.
              inert
              style={
                depth === 0 && offset
                  ? { transform: `translateX(${offset}px) rotate(${offset / 40}deg)` }
                  : undefined
              }
            >
              <PageImage view={view} onFail={() => drop(id)} />
            </div>
          );
        })}
      </div>
      <div className="sample-note">
        {/* All questions share one place, so the card is as tall as the longest and never jumps. */}
        <div className="sample-questions">
          {samples.map((s) => (
            <p key={s.question_id} aria-hidden={s !== current}>
              {s.question}
            </p>
          ))}
        </div>
        <div className="sample-actions">
          <button type="button" className="soft-button" onClick={() => onTry(current)}>
            Try this question
          </button>
          {count > 1 && (
            <div className="sample-turn">
              <button
                type="button"
                className="round-button"
                aria-label="Previous example"
                onClick={() => move(-1)}
              >
                <Icon name="back" />
              </button>
              <button
                type="button"
                className="round-button"
                aria-label="Next example"
                onClick={() => move(1)}
              >
                <Icon name="next" />
              </button>
            </div>
          )}
        </div>
      </div>
      <p className="sr-only" role="status">
        Example {front + 1} of {count}, from {nameOf(contracts, current.view.contractId)}:{" "}
        {current.question}
      </p>
    </aside>
  );
}
