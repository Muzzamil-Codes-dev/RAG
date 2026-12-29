import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "../App";

type Reply = [status: number, body?: unknown];
let replies: Record<string, Reply>;
let sent: { url: string; body: Record<string, string> }[];

const ME = { email: "ada@example.com", role: "member" };
const bodies = (url: string) => sent.filter((s) => s.url === url).map((s) => s.body);

beforeEach(() => {
  sent = [];
  replies = {
    "/auth/me": [401, { detail: "Sign in to go on." }],
    "/auth/config": [200, { captcha_site_key: "site", mail: "sent" }],
    "/status": [200, { status: "ok", api_key_set: true }],
    "/contracts": [200, []],
  };
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    sent.push({ url, body: typeof init?.body === "string" ? JSON.parse(init.body) : {} });
    const [status, body] = replies[url] ?? [404, { detail: "Not here" }];
    return body === undefined ? new Response(null, { status }) : Response.json(body, { status });
  });
  let solved = 0;
  let done = (_: string) => {};
  vi.stubGlobal("turnstile", {
    render: (_: Element, options: { callback: (token: string) => void }) => {
      done = options.callback;
      done(`token-${++solved}`);
      return "widget";
    },
    reset: () => done(`token-${++solved}`),
    remove: () => {},
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  location.hash = "";
});

const button = (name: string) => screen.findByRole("button", { name });
async function fillIn(email = "ada@example.com", password = "a long enough phrase") {
  await userEvent.type(await screen.findByLabelText("Email"), email);
  await userEvent.type(screen.getByLabelText(/^Password/), password);
}

test("signing in takes the password and then the code from the email", async () => {
  replies["/auth/login"] = [200, { ticket: "t1" }];
  replies["/auth/verify"] = [200, ME];
  render(<App />);
  await fillIn();
  await userEvent.click(await button("Sign in"));
  const code = await screen.findByLabelText("Code from the email");
  expect(bodies("/auth/login")).toEqual([
    { email: "ada@example.com", password: "a long enough phrase", captcha: "token-1" },
  ]);
  await userEvent.type(code, "123 456");
  await userEvent.click(await button("Go on"));
  expect(await screen.findByRole("navigation", { name: "Pages" })).toBeTruthy();
  expect(bodies("/auth/verify")).toEqual([{ ticket: "t1", code: "123456" }]);
});

test("a refused sign-in keeps the email, says why, and gets a new captcha token", async () => {
  replies["/auth/login"] = [401, { detail: "That email and password do not match an account." }];
  render(<App />);
  await fillIn();
  await userEvent.click(await button("Sign in"));
  expect((await screen.findByRole("alert")).textContent).toContain("do not match");
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("ada@example.com");
  await userEvent.click(await button("Sign in"));
  expect(bodies("/auth/login").map((b) => b.captcha)).toEqual(["token-1", "token-2"]);
});

test("pressing the button before the captcha is done does not start it again", async () => {
  let finish = (_: string) => {};
  const reset = vi.fn();
  vi.stubGlobal("turnstile", {
    render: (_: Element, options: { callback: (token: string) => void }) => {
      finish = options.callback;
      return "widget";
    },
    reset,
    remove: () => {},
  });
  replies["/auth/login"] = [200, { ticket: "t1" }];
  render(<App />);
  await fillIn();
  await userEvent.click(await button("Sign in"));
  expect((await screen.findByRole("alert")).textContent).toContain("still checking");
  expect(reset).not.toHaveBeenCalled();
  act(() => finish("late-token"));
  await userEvent.click(await button("Sign in"));
  expect(await screen.findByLabelText("Code from the email")).toBeTruthy();
});

test("a new account is made with the code", async () => {
  replies["/auth/register"] = [200, { ticket: "t2" }];
  render(<App />);
  await userEvent.click(await button("Create an account"));
  await fillIn();
  await userEvent.click(await button("Create my account"));
  expect(await screen.findByRole("heading", { name: "Check your email" })).toBeTruthy();
});

test("a forgotten password is replaced, and then you sign in", async () => {
  replies["/auth/forgot"] = [200, { ticket: "t3" }];
  replies["/auth/reset"] = [204];
  render(<App />);
  await userEvent.click(await button("Forgot your password?"));
  await userEvent.type(await screen.findByLabelText("Email"), "ada@example.com");
  await userEvent.click(await button("Send me a code"));
  await userEvent.type(await screen.findByLabelText("Code from the email"), "111222");
  await userEvent.type(screen.getByLabelText(/^New password/), "a fresh long phrase");
  await userEvent.click(await button("Save my new password"));
  expect((await screen.findByRole("status")).textContent).toContain("new password is saved");
  expect(bodies("/auth/reset")).toEqual([
    { ticket: "t3", code: "111222", password: "a fresh long phrase" },
  ]);
});

test("a session that ended leads back to signing in", async () => {
  replies["/auth/me"] = [200, ME];
  replies["/contracts"] = [401, { detail: "Sign in to go on." }];
  render(<App />);
  expect(await button("Sign in")).toBeTruthy();
});

test("a member has no Health page, and an admin has one", async () => {
  replies["/auth/me"] = [200, ME];
  location.hash = "#/health";
  render(<App />);
  expect((await screen.findByRole("link", { name: "Ask" })).getAttribute("aria-current")).toBe("page");
  expect(screen.queryByRole("link", { name: "Health" })).toBeNull();
  cleanup();
  replies["/auth/me"] = [200, { ...ME, role: "admin" }];
  render(<App />);
  expect(await screen.findByRole("link", { name: "Health" })).toBeTruthy();
});

test("signing out", async () => {
  replies["/auth/me"] = [200, ME];
  replies["/auth/logout"] = [204];
  render(<App />);
  await userEvent.click(await screen.findByText("ada@example.com"));
  await userEvent.click(await button("Sign out"));
  expect(await button("Sign in")).toBeTruthy();
  expect(bodies("/auth/logout")).toHaveLength(1);
});

test("signing out everywhere works when the session has already ended", async () => {
  replies["/auth/me"] = [200, ME];
  replies["/auth/logout-everywhere"] = [401, { detail: "Sign in to go on." }];
  render(<App />);
  await userEvent.click(await screen.findByText("ada@example.com"));
  await userEvent.click(await button("Sign out on every device"));
  expect(await button("Sign in")).toBeTruthy();
});

test("a server that is down is not mistaken for being signed out", async () => {
  replies["/auth/me"] = [503, { detail: "Sign-in is not available right now." }];
  render(<App />);
  expect((await screen.findByRole("alert")).textContent).toContain("not available");
  expect(await button("Try again")).toBeTruthy();
});
