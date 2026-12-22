import { useEffect, useState } from "react";
import { Icon } from "./Icon";

const LABEL = { idle: "Copy answer", copied: "Copied", failed: "Could not copy" } as const;

export function CopyButton({ text }: { text: string }) {
  const [state, setState] = useState<keyof typeof LABEL>("idle");
  useEffect(() => {
    if (state === "idle") return;
    const timer = setTimeout(() => setState("idle"), 2000);
    return () => clearTimeout(timer);
  }, [state]);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setState("copied");
    } catch {
      setState("failed");
    }
  };
  return (
    <button type="button" className="soft-button" onClick={() => void copy()}>
      <Icon name={state === "copied" ? "check" : "copy"} />
      <span aria-live="polite">{LABEL[state]}</span>
    </button>
  );
}
