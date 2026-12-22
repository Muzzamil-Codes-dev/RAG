import { useEffect, useState } from "react";
import examples from "../examples.json";
import { openTarget, type View } from "../lib/view";
import type { Example } from "./Examples";
import { PageImage } from "./PageImage";

const EXAMPLE = examples.examples.single[0]!;
/** The clause behind the first example. Its place on the page still comes from the server. */
const SOURCE = {
  kind: "quote",
  clause_id: "C009:2",
  quote:
    "either party gives at least sixty (60) days prior written notice of the non-renewal of this Agreement",
} as const;

/** Shows what an answer looks like, using a real page. Nothing is shown if it cannot load. */
export function SamplePage({ onTry }: { onTry: (example: Example) => void }) {
  const [view, setView] = useState<View | null>(null);
  useEffect(() => {
    let stale = false;
    openTarget(SOURCE).then(
      (next) => !stale && next.highlights.length > 0 && setView(next),
      () => {}, // Only a sample: the page is complete without it.
    );
    return () => {
      stale = true;
    };
  }, []);
  if (!view) return null;
  return (
    <aside className="sample" aria-label="An example">
      <div className="sample-paper">
        <PageImage view={view} />
      </div>
      <div className="sample-note">
        <p>{EXAMPLE.question}</p>
        <button type="button" className="soft-button" onClick={() => onTry(EXAMPLE)}>
          Try this question
        </button>
      </div>
    </aside>
  );
}
