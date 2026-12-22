import type { ReactNode, RefObject } from "react";
import type { Contract, Health } from "../lib/types";
import { ContractPicker } from "./ContractPicker";
import { Icon } from "./Icon";

export const SCOPES = {
  single: { label: "One contract", contracts: 1, followUp: "Ask another question about this contract" },
  compare: { label: "Compare two", contracts: 2, followUp: "Ask another question about these two" },
  portfolio: { label: "All contracts", contracts: 0, followUp: "Ask another question about all of them" },
} as const;
export type Scope = keyof typeof SCOPES;

export interface Draft {
  scope: Scope;
  picked: [string, string];
  text: string;
  firstAnswerOnly: boolean;
}

export const contractIdsOf = ({ scope, picked }: Draft) => picked.slice(0, SCOPES[scope].contracts);

interface Props {
  draft: Draft;
  onChange: (change: Partial<Draft>) => void;
  contracts: Contract[];
  disabled: boolean;
  /** An answer is on screen, so the next question follows it. */
  followUp: boolean;
  budget: Health["budget"];
  upload: ReactNode;
  textRef: RefObject<HTMLTextAreaElement | null>;
  onAsk: () => void;
  onOpenContract: (contractId: string) => void;
}

export function QuestionForm(props: Props) {
  const { draft, onChange, contracts, disabled, followUp, budget, upload, textRef } = props;
  const { scope, picked, text } = draft;
  const ids = contractIdsOf(draft);
  const same = ids.length === 2 && ids[0] !== "" && ids[0] === ids[1];
  const complete = text.trim() !== "" && ids.every(Boolean) && !same;
  const total = contracts.filter((c) => !c.uploaded).length;

  const pick = (slot: 0 | 1, id: string) => {
    onChange({ picked: slot === 0 ? [id, picked[1]] : [picked[0], id] });
    props.onOpenContract(id);
  };
  const submit = () => {
    if (complete && !disabled) props.onAsk();
  };

  return (
    <form
      className="composer"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <fieldset className="scopes">
        <legend className="sr-only">What to ask about</legend>
        {(Object.keys(SCOPES) as Scope[]).map((s) => (
          <label key={s}>
            <input
              type="radio"
              name="scope"
              checked={scope === s}
              onChange={() => onChange({ scope: s })}
            />
            <span>{SCOPES[s].label}</span>
          </label>
        ))}
      </fieldset>

      {scope === "portfolio" ? (
        <p className="hint">
          Looks across the {total || ""} public contracts. Key terms come from a checked register,
          and anything else is searched. Your uploads are not included.
        </p>
      ) : (
        <div className="pickers">
          {ids.map((id, slot) => (
            <ContractPicker
              key={slot}
              label={scope === "single" ? "Contract" : slot === 0 ? "First contract" : "Second contract"}
              contracts={contracts}
              value={id}
              onChange={(next) => pick(slot as 0 | 1, next)}
            />
          ))}
          {same && <p className="problem">Pick two different contracts to compare.</p>}
          {scope === "single" && upload}
        </div>
      )}

      <div className="question">
        <label htmlFor="question">{followUp ? SCOPES[scope].followUp : "Your question"}</label>
        <textarea
          id="question"
          ref={textRef}
          rows={2}
          value={text}
          maxLength={4000}
          aria-describedby={followUp ? "question-help" : undefined}
          onChange={(e) => onChange({ text: e.target.value })}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              submit();
            }
          }}
        />
        {followUp && (
          <p id="question-help" className="hint">
            Each question starts fresh, so include any details it needs.
          </p>
        )}
      </div>

      <div className="composer-end">
        <details className="options">
          <summary>
            Options{draft.firstAnswerOnly && ": first answer only"}
            <Icon name="down" />
          </summary>
          <label className="check">
            <input
              type="checkbox"
              checked={draft.firstAnswerOnly}
              onChange={(e) => onChange({ firstAnswerOnly: e.target.checked })}
            />
            <span>First answer only</span>
          </label>
          <p className="hint">Quicker and cheaper, but nothing double-checks it or looks further.</p>
          {budget && (
            <p className="hint">
              ${budget.spent_usd.toFixed(2)} of the ${budget.limit_usd.toFixed(2)} budget spent so far.
            </p>
          )}
        </details>
        <button type="submit" className="primary" disabled={!complete || disabled}>
          Ask
        </button>
      </div>
    </form>
  );
}
