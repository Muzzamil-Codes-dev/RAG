import { useRef, useState } from "react";
import examples from "../examples.json";
import { uploadContract, type Mode } from "../lib/api";
import type { Contract } from "../lib/types";

export interface Question {
  text: string;
  contractIds: string[];
}

const SCOPES = { single: "One contract", compare: "Compare two", portfolio: "All contracts" } as const;
type Scope = keyof typeof SCOPES;

interface Props {
  contracts: Contract[];
  running: boolean;
  disabled: boolean;
  onAsk: (question: Question, mode: Mode) => void;
  onStop: () => void;
  onOpenContract: (contractId: string) => void;
  onUploaded: (contract: Contract) => void;
}

export function QuestionForm(props: Props) {
  const { contracts, running, disabled, onAsk, onStop, onOpenContract, onUploaded } = props;
  const [scope, setScope] = useState<Scope>("single");
  const [picked, setPicked] = useState<[string, string]>(["", ""]);
  const [text, setText] = useState("");
  const [baseline, setBaseline] = useState(false);
  const [upload, setUpload] = useState<{ busy: boolean; error: string }>({ busy: false, error: "" });
  const fileInput = useRef<HTMLInputElement>(null);

  const wanted = { single: 1, compare: 2, portfolio: 0 }[scope];
  const contractIds = picked.slice(0, wanted);
  const same = wanted === 2 && picked[0] !== "" && picked[0] === picked[1];
  const complete = text.trim() !== "" && contractIds.every(Boolean) && !same;

  const pick = (slot: 0 | 1, id: string) => {
    setPicked(slot === 0 ? [id, picked[1]] : [picked[0], id]);
    if (id) onOpenContract(id);
  };

  const submit = () => {
    if (complete && !running && !disabled)
      onAsk({ text: text.trim(), contractIds }, baseline ? "baseline" : "adaptive");
  };

  const sendFile = async (file: File | undefined) => {
    if (!file) return;
    setUpload({ busy: true, error: "" });
    try {
      const contract = await uploadContract(file);
      onUploaded(contract);
      setScope("single");
      setPicked([contract.contract_id, ""]);
      onOpenContract(contract.contract_id);
      setUpload({ busy: false, error: "" });
    } catch (error) {
      setUpload({ busy: false, error: (error as Error).message });
    } finally {
      if (fileInput.current) fileInput.current.value = ""; // the same file can be chosen again
    }
  };

  return (
    <form
      className="question"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <fieldset className="scopes">
        <legend className="sr-only">What to ask about</legend>
        {(Object.keys(SCOPES) as Scope[]).map((s) => (
          <label key={s}>
            <input type="radio" name="scope" checked={scope === s} onChange={() => setScope(s)} />
            <span>{SCOPES[s]}</span>
          </label>
        ))}
      </fieldset>

      {scope === "portfolio" ? (
        <p className="hint">
          Asks across the 20 public contracts. Key terms come from a checked register; anything
          else is searched.
        </p>
      ) : (
        <div className="pickers">
          <ContractPicker
            label={scope === "compare" ? "First contract" : "Contract"}
            contracts={contracts}
            value={picked[0]}
            onChange={(id) => pick(0, id)}
          />
          {scope === "compare" && (
            <ContractPicker
              label="Second contract"
              contracts={contracts}
              value={picked[1]}
              onChange={(id) => pick(1, id)}
            />
          )}
        </div>
      )}
      {same && <p className="field-error">Pick two different contracts to compare.</p>}

      <label className="field">
        <span>Question</span>
        <textarea
          rows={3}
          value={text}
          maxLength={4000}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              submit();
            }
          }}
        />
      </label>

      <div className="actions">
        {running ? (
          <button type="button" className="primary" onClick={onStop}>
            Stop
          </button>
        ) : (
          <button type="submit" className="primary" disabled={!complete || disabled}>
            Ask
          </button>
        )}
        <label className="check">
          <input
            type="checkbox"
            checked={baseline}
            onChange={(e) => setBaseline(e.target.checked)}
          />
          <span>First answer only, no agent</span>
        </label>
        <button
          type="button"
          className="quiet"
          disabled={disabled || upload.busy}
          onClick={() => fileInput.current?.click()}
        >
          {upload.busy ? "Reading the PDF…" : "Upload a PDF"}
        </button>
        <input
          ref={fileInput}
          type="file"
          accept="application/pdf"
          hidden
          aria-label="Contract PDF"
          onChange={(e) => void sendFile(e.target.files?.[0])}
        />
      </div>
      {upload.error && (
        <p className="field-error" role="alert">
          {upload.error}
        </p>
      )}

      {text === "" && (
        <div className="examples">
          <h2>Try one of these</h2>
          <ul>
            {examples.examples[scope].map((example) => (
              <li key={example.question_id}>
                <button
                  type="button"
                  onClick={() => {
                    setText(example.question);
                    const [a = "", b = ""] = example.contract_ids;
                    if (a) setPicked([a, b]);
                    if (a) onOpenContract(a);
                  }}
                >
                  {example.question}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </form>
  );
}

function ContractPicker(props: {
  label: string;
  contracts: Contract[];
  value: string;
  onChange: (id: string) => void;
}) {
  const groups: [string, Contract[]][] = [
    ["Your uploads", props.contracts.filter((c) => c.uploaded)],
    ["Public contracts", props.contracts.filter((c) => !c.uploaded)],
  ];
  return (
    <label className="field">
      <span>{props.label}</span>
      <select value={props.value} onChange={(e) => props.onChange(e.target.value)}>
        <option value="">Choose a contract</option>
        {groups.map(
          ([name, items]) =>
            items.length > 0 && (
              <optgroup key={name} label={name}>
                {items.map((c) => (
                  <option key={c.contract_id} value={c.contract_id}>
                    {c.contract_id} · {c.title}
                    {c.parties && ` · ${c.parties}`}
                  </option>
                ))}
              </optgroup>
            ),
        )}
      </select>
    </label>
  );
}
