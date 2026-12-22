import { useCallback, useEffect, useRef, useState, type PointerEvent } from "react";

/** 1 is the next page, reached by swiping left. -1 is the previous one. */
export type Step = 1 | -1;

const FAR = 90; // px: a drag this long is a swipe, however slow
const FLICK_SPEED = 0.5; // px per ms
const FLICK_LENGTH = 24; // px: anything shorter is a click with an unsteady hand
const RECENT = 100; // ms: only the end of a drag tells how fast it was let go
const WHEEL_LENGTH = 40; // px
const WHEEL_PAUSE = 150; // ms without wheel events ends a trackpad gesture

interface Drag {
  pointer: number;
  startX: number;
  trail: { x: number; time: number }[];
}

/** Which way a drag that ended here goes, if it goes at all. */
function stepOf(drag: Drag, x: number, time: number): Step | null {
  const moved = x - drag.startX;
  const from = drag.trail.find((point) => time - point.time <= RECENT);
  const speed = from ? (x - from.x) / Math.max(time - from.time, 1) : 0;
  const forward = speed * Math.sign(moved);
  // Flicking back towards the start means the reader changed their mind.
  if (forward < -FLICK_SPEED) return null;
  const swiped =
    Math.abs(moved) >= FAR || (Math.abs(moved) >= FLICK_LENGTH && forward >= FLICK_SPEED);
  if (!swiped) return null;
  return moved < 0 ? 1 : -1;
}

/** Lets an element be dragged sideways by mouse, touch or pen, or swiped with a trackpad. */
export function useSwipe<T extends HTMLElement>(onSwipe: (step: Step) => void, enabled: boolean) {
  const drag = useRef<Drag | null>(null);
  const [offset, setOffset] = useState<number | null>(null);
  const latest = useRef(onSwipe);
  useEffect(() => {
    latest.current = onSwipe;
  });

  const ref = useCallback(
    (element: T | null) => {
      if (!element || !enabled) return;
      let total = 0;
      let moved = false;
      let pause: ReturnType<typeof setTimeout> | undefined;
      const onWheel = (e: WheelEvent) => {
        if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
        e.preventDefault(); // Otherwise the browser may go back a page.
        clearTimeout(pause);
        pause = setTimeout(() => {
          total = 0;
          moved = false;
        }, WHEEL_PAUSE);
        total += e.deltaX;
        // A trackpad keeps sending events after the fingers lift. They belong to the same swipe.
        if (moved || Math.abs(total) < WHEEL_LENGTH) return;
        moved = true;
        latest.current(total > 0 ? 1 : -1);
      };
      // React listens for wheel passively, where preventDefault does nothing.
      element.addEventListener("wheel", onWheel, { passive: false });
      return () => {
        clearTimeout(pause);
        element.removeEventListener("wheel", onWheel);
      };
    },
    [enabled],
  );

  const release = () => {
    drag.current = null;
    setOffset(null);
  };

  return {
    ref,
    /** How far the page has been dragged, or null when nobody is holding it. */
    offset,
    handlers: {
      onPointerDown: (e: PointerEvent<T>) => {
        if (!enabled || drag.current || e.button !== 0) return;
        e.currentTarget.setPointerCapture(e.pointerId);
        drag.current = {
          pointer: e.pointerId,
          startX: e.clientX,
          trail: [{ x: e.clientX, time: e.timeStamp }],
        };
        setOffset(0);
      },
      onPointerMove: (e: PointerEvent<T>) => {
        const held = drag.current;
        if (held?.pointer !== e.pointerId) return;
        held.trail = held.trail.filter((point) => e.timeStamp - point.time <= RECENT);
        held.trail.push({ x: e.clientX, time: e.timeStamp });
        setOffset(e.clientX - held.startX);
      },
      onPointerUp: (e: PointerEvent<T>) => {
        const held = drag.current;
        if (held?.pointer !== e.pointerId) return;
        release();
        const step = stepOf(held, e.clientX, e.timeStamp);
        if (step) onSwipe(step);
      },
      // Also follows a cancelled pointer, such as a touch that became a vertical scroll.
      onLostPointerCapture: (e: PointerEvent<T>) => {
        if (drag.current?.pointer === e.pointerId) release();
      },
    },
  };
}
