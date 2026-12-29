import { useEffect, useRef, useState } from "react";

interface Options {
  sitekey: string;
  action: string;
  theme: "light";
  size: "flexible";
  callback: (token: string) => void;
  "expired-callback": () => void;
  "error-callback": () => void;
}
interface Turnstile {
  render: (where: Element, options: Options) => string;
  reset: (id: string) => void;
  remove: (id: string) => void;
}
declare global {
  interface Window {
    turnstile?: Turnstile;
  }
}

const SCRIPT = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
let loading: Promise<Turnstile> | null = null;

function load(): Promise<Turnstile> {
  if (window.turnstile) return Promise.resolve(window.turnstile);
  loading ??= new Promise<Turnstile>((resolve, reject) => {
    const script = document.createElement("script");
    script.src = SCRIPT;
    script.onload = () => (window.turnstile ? resolve(window.turnstile) : reject(new Error()));
    script.onerror = () => reject(new Error());
    document.head.append(script);
  }).catch((error: unknown) => {
    loading = null; // so that opening the form again tries again
    throw error;
  });
  return loading;
}

interface Props {
  siteKey: string;
  /** Which form this is for. The server checks that a token is used only there. */
  action: string;
  /** A token works once, so each new `attempt` asks for a new one. */
  attempt: number;
  onToken: (token: string) => void;
}

/** Cloudflare's check that this is a person. Most people only see it tick itself. */
export function Captcha({ siteKey, action, attempt, onToken }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const widget = useRef<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let gone = false;
    load().then(
      (turnstile) => {
        if (gone || !box.current) return;
        widget.current = turnstile.render(box.current, {
          sitekey: siteKey,
          action,
          theme: "light",
          size: "flexible",
          callback: (token) => {
            setFailed(false);
            onToken(token);
          },
          "expired-callback": () => onToken(""),
          "error-callback": () => {
            onToken("");
            setFailed(true);
          },
        });
      },
      () => !gone && setFailed(true),
    );
    return () => {
      gone = true;
      if (widget.current) window.turnstile?.remove(widget.current);
      widget.current = null;
    };
  }, [siteKey, action, onToken]);

  useEffect(() => {
    if (attempt === 0 || !widget.current) return;
    onToken("");
    window.turnstile?.reset(widget.current);
  }, [attempt, onToken]);

  return (
    <>
      <div className="captcha" ref={box} />
      {failed && (
        <p className="problem" role="alert">
          The check that you are a person did not load. Turn off your ad blocker for this page, then
          reload it.
        </p>
      )}
    </>
  );
}
