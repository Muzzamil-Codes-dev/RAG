/** Signing in and out. The session itself is a cookie that this code cannot read. */
import { json, problem, send } from "./api";

export interface Me {
  email: string;
  role: "member" | "admin";
}
export interface AuthConfig {
  captcha_site_key: string;
  mail: "sent" | "local_folder";
}
type Ticket = { ticket: string };

async function post(path: string, body: object = {}, by: typeof send = fetch): Promise<Response> {
  const response = await by(`/auth/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(await problem(response));
  return response;
}

/** Null when nobody is signed in. Any other failure is thrown. */
export async function getMe(): Promise<Me | null> {
  const response = await fetch("/auth/me");
  return response.status === 401 ? null : json<Me>(response);
}

export const getAuthConfig = () => fetch("/auth/config").then(json<AuthConfig>);

type WithEmail = { email: string; captcha: string };
type WithPassword = WithEmail & { password: string };
export const signIn = (form: WithPassword) => post("login", form).then(json<Ticket>);
export const signUp = (form: WithPassword) => post("register", form).then(json<Ticket>);
export const forgot = (form: WithEmail) => post("forgot", form).then(json<Ticket>);
export const verify = (form: Ticket & { code: string }) => post("verify", form).then(json<Me>);
export const reset = (form: Ticket & { code: string; password: string }) => post("reset", form);
export const resend = (ticket: string) => post("resend", { ticket });
/** Through `send`, so that a session that has already ended counts as signed out. */
export const signOut = (everywhere: boolean) =>
  post(everywhere ? "logout-everywhere" : "logout", {}, send);
