import { useRef, useState } from "react";
import { type Me, signOut } from "../lib/auth";
import { Icon } from "./Icon";

export function AccountMenu({ me, onSignedOut }: { me: Me; onSignedOut: () => void }) {
  const menu = useRef<HTMLDetailsElement>(null);
  const [problem, setProblem] = useState("");
  const close = () => menu.current?.removeAttribute("open");
  // Shown as signed out only once the server says so.
  const leave = (everywhere: boolean) =>
    signOut(everywhere).then(onSignedOut, (e: Error) => setProblem(e.message));

  return (
    <details
      className="account"
      ref={menu}
      onKeyDown={(e) => e.key === "Escape" && close()}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && close()}
    >
      <summary>
        <span className="who">{me.email}</span>
        <Icon name="down" />
      </summary>
      <div className="account-menu">
        <button type="button" onClick={() => leave(false)}>
          Sign out
        </button>
        <button type="button" onClick={() => leave(true)}>
          Sign out on every device
        </button>
        {problem && (
          <p className="problem" role="alert">
            {problem}
          </p>
        )}
      </div>
    </details>
  );
}
