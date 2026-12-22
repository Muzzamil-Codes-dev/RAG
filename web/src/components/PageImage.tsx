import { useEffect, useRef, useState } from "react";
import { pageUrl } from "../lib/api";
import type { View } from "../lib/view";

/** One page of a contract, scrolled to its highlight. */
export function PageImage({ view, onFail }: { view: View; onFail?: () => void }) {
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
    <div
      ref={scroller}
      className="page-scroll"
      tabIndex={0}
      role="region"
      aria-label={`Page ${view.page}`}
    >
      {failed === url ? (
        <p className="problem">This page could not be loaded.</p>
      ) : (
        <div className="page" data-loading={loaded !== url}>
          <img
            src={url}
            alt={`${view.contractId}, page ${view.page}`}
            onLoad={() => setLoaded(url)}
            onError={() => {
              setFailed(url);
              onFail?.();
            }}
          />
          {loaded === url &&
            rects.map(([x0, y0, x1, y1], i) => (
              <mark
                // Keyed by place, so a new quote on the same page is drawn afresh.
                key={`${x0} ${y0}`}
                ref={i === 0 ? firstMark : undefined}
                aria-hidden="true"
                style={{
                  left: `${x0 * 100}%`,
                  top: `${y0 * 100}%`,
                  width: `${(x1 - x0) * 100}%`,
                  height: `${(y1 - y0) * 100}%`,
                  animationDelay: `${200 + i * 140}ms`,
                }}
              />
            ))}
        </div>
      )}
    </div>
  );
}
