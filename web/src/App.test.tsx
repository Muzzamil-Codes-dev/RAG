import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  location.hash = "";
});

test("the header leads to the health page", async () => {
  vi.stubGlobal("fetch", async (url: string) =>
    url === "/auth/me"
      ? Response.json({ email: "ada@example.com", role: "admin" })
      : Response.json({ detail: "Not here" }, { status: 500 }),
  );
  location.hash = "#/health";
  render(<App />);
  const tabs = within(await screen.findByRole("navigation", { name: "Pages" })).getAllByRole("link");
  expect(tabs.map((tab) => tab.textContent)).toEqual(["Ask", "Summarise", "Results", "Health"]);
  expect(tabs[3]!.getAttribute("aria-current")).toBe("page");
  expect(await screen.findByRole("heading", { name: "How is the app doing?" })).toBeTruthy();
});
