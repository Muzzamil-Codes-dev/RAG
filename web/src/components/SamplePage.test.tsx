import { cleanup, createEvent, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { samples } from "../examples.json";
import { SamplePage } from "./SamplePage";

const count = samples.length;
let missing: string[];

beforeEach(() => {
  missing = [];
  // jsdom has no pointer capture.
  Element.prototype.setPointerCapture = vi.fn();
  vi.stubGlobal("fetch", async (url: string) => {
    if (missing.some((id) => url.startsWith(`/contracts/${id}/`)))
      return Response.json({ detail: "Not found." }, { status: 404 });
    if (url.includes("/highlights")) return Response.json([{ page: 2, rects: [[0.1, 0.2, 0.5, 0.3]] }]);
    return Response.json({ page_start: 2, page_end: 2, text: "" });
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open() {
  const onTry = vi.fn();
  render(<SamplePage contracts={[]} onTry={onTry} />);
  const pile = await screen.findByRole("group", { name: /Contract pages/ });
  return { user: userEvent.setup(), onTry, pile };
}

/** Drags sideways by `distance` pixels over `ms` milliseconds. */
function drag(pile: HTMLElement, distance: number, ms: number, end: "pointerUp" | "lostPointerCapture" = "pointerUp") {
  const at = (type: "pointerDown" | "pointerMove" | typeof end, part: number) => {
    const event = createEvent[type](pile, { pointerId: 1, button: 0, clientX: 300 + distance * part });
    Object.defineProperty(event, "timeStamp", { value: 1000 + ms * part });
    fireEvent(pile, event);
  };
  at("pointerDown", 0);
  for (const part of [0.25, 0.5, 0.75, 1]) at("pointerMove", part);
  at(end, 1);
}
const expectFront = (i: number) => {
  const status = screen.getByRole("status").textContent;
  expect(status).toContain(`Example ${i + 1} of ${count}`);
  expect(status).toContain(samples[i]!.question);
};

test("swiping left shows the next page and swiping right the previous one", async () => {
  const { pile } = await open();
  expectFront(0);
  drag(pile, -200, 1000);
  expectFront(1);
  drag(pile, 200, 1000);
  expectFront(0);
});

test("a quick flick is enough, but a short drag, a click or a cancelled touch is not", async () => {
  const { pile } = await open();
  drag(pile, -60, 1000);
  drag(pile, -10, 10);
  drag(pile, 0, 50);
  drag(pile, -200, 1000, "lostPointerCapture");
  expectFront(0);
  drag(pile, -60, 80);
  expectFront(1);
});

test("the page follows the pointer until it is let go", async () => {
  const { pile } = await open();
  const front = pile.querySelector<HTMLElement>('[data-depth="0"]')!;
  fireEvent.pointerDown(pile, { pointerId: 1, button: 0, clientX: 300 });
  fireEvent.pointerMove(pile, { pointerId: 1, clientX: 340 });
  fireEvent.pointerMove(pile, { pointerId: 2, clientX: 900 }); // A second finger changes nothing.
  expect(front.style.transform).toBe("translateX(40px) rotate(1deg)");
  fireEvent.lostPointerCapture(pile, { pointerId: 1 });
  expect(front.style.transform).toBe("");
});

test("the pile loops both ways", async () => {
  const { pile } = await open();
  drag(pile, 200, 1000);
  expectFront(count - 1);
  drag(pile, -200, 1000);
  expectFront(0);
  for (let i = 0; i < count; i++) drag(pile, -200, 1000);
  expectFront(0);
});

test("buttons and arrow keys turn the page too", async () => {
  const { user, pile } = await open();
  await user.click(screen.getByRole("button", { name: "Next example" }));
  expectFront(1);
  await user.click(screen.getByRole("button", { name: "Previous example" }));
  expectFront(0);
  pile.focus();
  await user.keyboard("{ArrowRight}{ArrowRight}");
  expectFront(2);
  await user.keyboard("{ArrowLeft}");
  expectFront(1);
  await user.keyboard("{Alt>}{ArrowLeft}{/Alt}");
  expectFront(1);
});

test("one trackpad swipe turns one page and does not reach the browser", async () => {
  const { pile } = await open();
  const wheel = (deltaX: number, deltaY = 0) => fireEvent.wheel(pile, { deltaX, deltaY });
  expect(wheel(0, 80)).toBe(true); // Vertical scrolling is left alone.
  for (const deltaX of [20, 60, 90, 40, 10]) expect(wheel(deltaX)).toBe(false);
  expectFront(1);
  await new Promise((done) => setTimeout(done, 200));
  wheel(-60);
  expectFront(0);
});

test("the question tried is the one of the page in front", async () => {
  const { user, onTry, pile } = await open();
  drag(pile, -200, 1000);
  await user.click(screen.getByRole("button", { name: "Try this question" }));
  expect(onTry).toHaveBeenCalledExactlyOnceWith(expect.objectContaining(samples[1]!));
});

test("a page that cannot be loaded is left out", async () => {
  missing = samples.slice(0, 2).map((s) => s.contract_ids[0]!);
  const { pile } = await open();
  expect(screen.getByRole("status").textContent).toContain(`Example 1 of ${count - 2}`);
  // The clause was found, but its picture was not.
  fireEvent.error(pile.querySelector("img")!);
  expect(screen.getByRole("status").textContent).toContain(samples[3]!.question);
  expect(screen.queryByRole("button", { name: "Next example" })).toBeNull();
});

test("nothing is shown when no page can be loaded", async () => {
  missing = samples.map((s) => s.contract_ids[0]!);
  const { container } = render(<SamplePage contracts={[]} onTry={() => {}} />);
  await new Promise((done) => setTimeout(done, 20));
  expect(container.innerHTML).toBe("");
});
