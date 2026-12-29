import { type FormEvent, type ReactNode, useCallback, useEffect, useId, useRef, useState } from "react";
import {
  type AuthConfig,
  forgot,
  getAuthConfig,
  type Me,
  resend,
  reset,
  signIn,
  signUp,
  verify,
} from "../lib/auth";
import { Captcha } from "./Captcha";
import { Brand } from "./Brand";
import { Icon } from "./Icon";

type Form = "login" | "register" | "forgot";
type Step = { at: Form } | { at: "code" | "reset"; ticket: string };

const FORMS = {
  login: { title: "Welcome back", lead: "Sign in to go on reading.", button: "Sign in" },
  register: {
    title: "Create your account",
    lead: "It takes a minute. We send a code to your email to check that it is yours.",
    button: "Create my account",
  },
  forgot: {
    title: "Choose a new password",
    lead: "Tell us your email and we will send you a code.",
    button: "Send me a code",
  },
} as const;

/** Everything before the app: signing in, signing up, the code, and a new password. */
export function SignIn({ onSignedIn }: { onSignedIn: (me: Me) => void }) {
  const [step, setStep] = useState<Step>({ at: "login" });
  const [email, setEmail] = useState("");
  const [saved, setSaved] = useState(false);
  const [config, setConfig] = useState<AuthConfig | null>(null);
  const [problem, setProblem] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const first = useRef(true);

  useEffect(() => {
    getAuthConfig().then(setConfig, (e: Error) => setProblem(e.message));
  }, []);
  useEffect(() => {
    // Each step replaces the last one, so say where we are now.
    if (!first.current) heading.current?.focus();
    first.current = false;
  }, [step]);

  const go = (next: Step) => {
    setSaved(false);
    setStep(next);
  };
  const title = "ticket" in step ? "Check your email" : FORMS[step.at].title;

  return (
    <div className="door">
      <header className="top">
        <Brand />
      </header>
      <main className="welcome">
        <Example />
        <section className="card" aria-labelledby="welcome-title" key={step.at}>
          <h1 id="welcome-title" ref={heading} tabIndex={-1}>
            {title}
          </h1>
          {saved && (
            <p className="saved" role="status">
              <Icon name="check" /> Your new password is saved. Sign in with it.
            </p>
          )}
          {problem && (
            <p className="problem" role="alert">
              {problem}
            </p>
          )}
          {"ticket" in step ? (
            <CodeForm
              {...step}
              email={email}
              local={config?.mail === "local_folder"}
              onSignedIn={onSignedIn}
              onSaved={() => {
                setStep({ at: "login" });
                setSaved(true);
              }}
              onBack={() => go({ at: step.at === "reset" ? "forgot" : "login" })}
            />
          ) : (
            <EmailForm
              form={step.at}
              email={email}
              onEmail={setEmail}
              siteKey={config?.captcha_site_key ?? ""}
              onTicket={(ticket) => go({ at: step.at === "forgot" ? "reset" : "code", ticket })}
              onForm={(at) => go({ at })}
            />
          )}
        </section>
      </main>
    </div>
  );
}

interface EmailFormProps {
  form: Form;
  email: string;
  onEmail: (email: string) => void;
  siteKey: string;
  onTicket: (ticket: string) => void;
  onForm: (form: Form) => void;
}

function EmailForm({ form, email, onEmail, siteKey, onTicket, onForm }: EmailFormProps) {
  const [password, setPassword] = useState("");
  const [captcha, setCaptcha] = useState("");
  const { busy, problem, tries, submit } = useSubmit();
  const takeToken = useCallback((token: string) => setCaptcha(token), []);
  const { lead, button } = FORMS[form];

  const send = () => {
    if (!captcha) throw new NotSent("One moment: we are still checking that you are a person.");
    if (form === "forgot") return forgot({ email, captcha });
    return (form === "login" ? signIn : signUp)({ email, password, captcha });
  };

  return (
    <form onSubmit={submit(async () => onTicket((await send()).ticket))}>
      <p className="lead">{lead}</p>
      <Field label="Email">
        {(id) => (
          <input
            id={id}
            type="email"
            autoComplete="username"
            required
            maxLength={254}
            value={email}
            onChange={(e) => onEmail(e.target.value)}
          />
        )}
      </Field>
      {form !== "forgot" && (
        <PasswordField label="Password" isNew={form === "register"} value={password} onChange={setPassword} />
      )}
      {form === "login" && (
        <button type="button" className="text-button" onClick={() => onForm("forgot")}>
          Forgot your password?
        </button>
      )}
      {siteKey && <Captcha siteKey={siteKey} action={form} attempt={tries} onToken={takeToken} />}
      <Problem text={problem} />
      <button type="submit" className="primary" disabled={busy}>
        {busy ? "One moment…" : button}
      </button>
      <p className="other-way">
        {form === "login" ? "New here? " : "Already have an account? "}
        <button
          type="button"
          className="text-button"
          onClick={() => onForm(form === "login" ? "register" : "login")}
        >
          {form === "login" ? "Create an account" : "Go to sign in"}
        </button>
      </p>
    </form>
  );
}

interface CodeFormProps {
  at: "code" | "reset";
  ticket: string;
  email: string;
  local: boolean;
  onSignedIn: (me: Me) => void;
  onSaved: () => void;
  onBack: () => void;
}

function CodeForm({ at, ticket, email, local, onSignedIn, onSaved, onBack }: CodeFormProps) {
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const { busy, problem, submit } = useSubmit();

  const send = async () => {
    const digits = code.replace(/\D/g, "");
    if (at === "code") return onSignedIn(await verify({ ticket, code: digits }));
    await reset({ ticket, code: digits, password });
    onSaved();
  };

  return (
    <form onSubmit={submit(send)}>
      <p className="lead">
        We sent a letter to <strong>{email}</strong>. If it holds a code, type it here within 10
        minutes.
      </p>
      {local && (
        <p className="hint">
          This copy of the app has no mail server, so the letter is a file in <code>data/outbox</code>.
        </p>
      )}
      <Field label="Code from the email">
        {(id) => (
          <input
            id={id}
            className="code"
            inputMode="numeric"
            autoComplete="one-time-code"
            required
            maxLength={12}
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
        )}
      </Field>
      {at === "reset" && (
        <PasswordField label="New password" isNew value={password} onChange={setPassword} />
      )}
      <Problem text={problem} />
      <button type="submit" className="primary" disabled={busy}>
        {busy ? "One moment…" : at === "code" ? "Go on" : "Save my new password"}
      </button>
      <div className="other-way">
        <Resend ticket={ticket} />
        <button type="button" className="text-button" onClick={onBack}>
          Start again
        </button>
      </div>
    </form>
  );
}

const PAUSE_S = 30;

function Resend({ ticket }: { ticket: string }) {
  const [wait, setWait] = useState(PAUSE_S);
  const [note, setNote] = useState("");
  useEffect(() => {
    if (wait === 0) return;
    const timer = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);

  const again = () => {
    setWait(PAUSE_S);
    resend(ticket).then(
      () => setNote("If the last code was still good, a new one is on its way."),
      (e: Error) => setNote(e.message),
    );
  };
  return (
    <>
      <button type="button" className="text-button" disabled={wait > 0} onClick={again}>
        {wait > 0 ? `Send a new code (in ${wait} s)` : "Send a new code"}
      </button>
      <p className="hint" aria-live="polite">
        {note}
      </p>
    </>
  );
}

interface PasswordFieldProps {
  label: string;
  isNew: boolean;
  value: string;
  onChange: (password: string) => void;
}

function PasswordField({ label, isNew, value, onChange }: PasswordFieldProps) {
  const [shown, setShown] = useState(false);
  return (
    <Field label={label} hint={isNew ? "At least 12 characters. A short sentence works well." : undefined}>
      {(id, hintId) => (
        <span className="with-button">
          <input
            id={id}
            type={shown ? "text" : "password"}
            autoComplete={isNew ? "new-password" : "current-password"}
            aria-describedby={hintId}
            required
            minLength={isNew ? 12 : undefined}
            maxLength={128}
            value={value}
            onChange={(e) => onChange(e.target.value)}
          />
          <button type="button" className="text-button" aria-pressed={shown} onClick={() => setShown(!shown)}>
            Show<span className="sr-only"> what I type</span>
          </button>
        </span>
      )}
    </Field>
  );
}

interface FieldProps {
  label: string;
  hint?: string;
  children: (id: string, hintId?: string) => ReactNode;
}

function Field({ label, hint, children }: FieldProps) {
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children(id, hintId)}
      {hint && (
        <p className="hint" id={hintId}>
          {hint}
        </p>
      )}
    </div>
  );
}

const Problem = ({ text }: { text: string }) =>
  text ? (
    <p className="problem" role="alert">
      {text}
    </p>
  ) : null;

/** Nothing reached the server, so the captcha token was not used. */
class NotSent extends Error {}

/** One request at a time, with its error. `tries` counts the ones that the server refused. */
function useSubmit() {
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [tries, setTries] = useState(0);
  const submit = (send: () => Promise<void>) => async (event: FormEvent) => {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setProblem("");
    try {
      await send();
    } catch (error) {
      setProblem((error as Error).message);
      if (!(error instanceof NotSent)) setTries((n) => n + 1);
    }
    setBusy(false);
  };
  return { busy, problem, tries, submit };
}

/** What the app does, in one small picture. */
function Example() {
  return (
    <aside className="example" aria-label="What this app does">
      <p className="asked">When do I have to pay?</p>
      <blockquote>
        <p>
          4.2 The Buyer shall pay each invoice{" "}
          <mark>within thirty (30) days of receiving it</mark>, unless the parties agree otherwise in
          writing.
        </p>
      </blockquote>
      <p>Ask a contract a question, and see the exact words that answer it.</p>
    </aside>
  );
}
