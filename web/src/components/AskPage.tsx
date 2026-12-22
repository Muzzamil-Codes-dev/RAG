import { useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { ask, getContracts, type Mode } from "../lib/api";
import { nameOf } from "../lib/contracts";
import type { Answer, Citation, Contract, FirstAnswer, Health, Step } from "../lib/types";
import { useFileDrop } from "../lib/useFileDrop";
import type { Target } from "../lib/view";
import { STATUS } from "../lib/words";
import { AnswerView } from "./AnswerView";
import { DocumentPane } from "./DocumentPane";
import { Examples, type Example } from "./Examples";
import { contractIdsOf, QuestionForm, type Draft } from "./QuestionForm";
import { SamplePage } from "./SamplePage";
import { Steps } from "./Steps";
import { UploadPdf, useUpload } from "./UploadPdf";
import { Working } from "./Working";

interface Question {
  question: string;
  contractIds: string[];
  mode: Mode;
}
interface Asked extends Question {
  steps: Step[];
  /** Shown while it is being checked. Gone as soon as it fails the check. */
  first: FirstAnswer | null;
}
type Run =
  | { state: "idle" }
  | ({ state: "running" } & Asked)
  | ({ state: "failed"; message: string } & Asked)
  | ({ state: "done"; answer: Answer } & Asked);

const EMPTY: Draft = { scope: "single", picked: ["", ""], text: "", firstAnswerOnly: false };

interface Props {
  ready: boolean;
  budget: Health["budget"];
  onSpent: () => void;
}

export function AskPage({ ready, budget, onSpent }: Props) {
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [draft, setDraft] = useState(EMPTY);
  const [run, setRun] = useState<Run>({ state: "idle" });
  const [target, setTarget] = useState<Target | null>(null);
  const abort = useRef<AbortController | null>(null);
  const conversation = useRef<HTMLDivElement>(null);
  const text = useRef<HTMLTextAreaElement>(null);
  const change = (next: Partial<Draft>) => setDraft((d) => ({ ...d, ...next }));
  const running = run.state === "running";

  useEffect(() => {
    if (ready) getContracts().then(setContracts, () => setContracts([]));
  }, [ready]);
  useEffect(() => () => abort.current?.abort(), []);
  useEffect(() => {
    // The form is put away while working, so the focus moves on to what replaced it.
    if (running) conversation.current?.focus();
  }, [running]);

  const openFirstQuote = ({ claims }: FirstAnswer) => {
    const quote = claims[0]?.citations[0];
    if (quote) setTarget({ kind: "quote", ...quote });
  };

  /** `fresh` asks again instead of taking the saved answer. */
  const start = async ({ question, contractIds, mode }: Question, fresh?: boolean) => {
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    const asked: Asked = { question, contractIds, mode, steps: [], first: null };
    setRun({ state: "running", ...asked });
    try {
      const answer = await ask(
        { question, contract_ids: contractIds, mode, fresh },
        (step) => {
          if (controller.signal.aborted) return;
          asked.steps = [...asked.steps, step];
          if (asked.first && step.kind === "verify" && !step.detail.accepted) {
            asked.first = null;
            setTarget({ kind: "contract", contract_id: contractIds[0]! });
          }
          setRun({ state: "running", ...asked });
        },
        (first) => {
          if (controller.signal.aborted) return;
          asked.first = first;
          setRun({ state: "running", ...asked });
          openFirstQuote(first);
        },
        controller.signal,
      );
      setRun({ state: "done", ...asked, answer });
      // A question typed before "Check again" is not the one that was just answered.
      setDraft((d) => (d.text.trim() === question ? { ...d, text: "" } : d));
      // Already open if this answer was shown early, and the reader may have moved on since.
      if (!asked.first) openFirstQuote(answer);
    } catch (error) {
      if (controller.signal.aborted) return;
      setRun({ state: "failed", ...asked, message: (error as Error).message });
    } finally {
      onSpent();
    }
  };

  const askDraft = () =>
    start({
      question: draft.text.trim(),
      contractIds: contractIdsOf(draft),
      mode: draft.firstAnswerOnly ? "baseline" : "adaptive",
    });
  const checkAgain = (asked: Question) => {
    // Back in the form in case this fails or is stopped, unless a new question is there.
    if (!draft.text.trim()) change({ text: asked.question });
    void start(asked, true);
  };
  const askAnother = () => text.current?.focus();
  const stop = () => {
    abort.current?.abort();
    flushSync(() => setRun({ state: "idle" })); // The form must be visible to take the focus.
    askAnother();
  };

  const openCitation = useCallback(({ clause_id, quote }: Citation) => {
    setTarget({ kind: "quote", clause_id, quote });
    revealDocument();
  }, []);
  const openClause = useCallback((clause_id: string) => {
    setTarget({ kind: "clause", clause_id });
    revealDocument();
  }, []);
  const openContract = (contract_id: string) => setTarget({ kind: "contract", contract_id });

  const tryExample = ({ question, contract_ids: [first = "", second = ""] }: Example) => {
    change(first ? { text: question, picked: [first, second] } : { text: question });
    if (first) openContract(first);
    askAnother();
  };

  const upload = useUpload((contract) => {
    setContracts((all) => [...all, contract]);
    change({ scope: "single", picked: [contract.contract_id, ""] });
    openContract(contract.contract_id);
  });
  const drop = useFileDrop((files) => void upload.send(files), ready && !running && !upload.busy);

  const result = run.state === "done" ? run.answer : null;
  const shown = result ?? (run.state === "running" ? run.first : null);

  const welcome = run.state === "idle" && !target;
  return (
    <main
      className="ask"
      data-layout={welcome ? "welcome" : target ? "beside" : "alone"}
      {...drop.handlers}
    >
      <div className="work">
        {welcome ? (
          <div className="greeting">
            <h1>What would you like to know about a contract?</h1>
            <p>
              Pick one, ask in plain English, and see the answer highlighted on the page it came
              from.
            </p>
          </div>
        ) : (
          <h1 className="sr-only">Ask about a contract</h1>
        )}

        <p className="sr-only" role="status">
          {running && run.first && "A first answer is ready. I am still checking it."}
          {run.state === "done" && `${STATUS[run.answer.status].label}. The result is ready.`}
        </p>
        {run.state !== "idle" && (
          <div ref={conversation} className="conversation" tabIndex={-1}>
            <header className="asked">
              <h2>{run.question}</h2>
              <p>
                {run.contractIds.map((id) => nameOf(contracts, id)).join(" compared with ") ||
                  "Across all public contracts"}
              </p>
            </header>
            {run.state === "running" && !run.first && (
              <Working
                steps={run.steps}
                asked={{
                  allContracts: run.contractIds.length === 0,
                  firstAnswerOnly: run.mode === "baseline",
                }}
                onStop={stop}
              />
            )}
            {run.state === "failed" && (
              <div className="failed" role="alert">
                <p>{run.message}</p>
                {draft.text.trim() === run.question && (
                  <p>Your question is still below, so you can try again.</p>
                )}
              </div>
            )}
            {shown && (
              <AnswerView
                question={run.question}
                answer={shown}
                result={result}
                contracts={contracts}
                selected={target?.kind === "quote" ? target : null}
                onCitation={openCitation}
                onClause={openClause}
                onAskAnother={askAnother}
                onCheckAgain={() => checkAgain(run)}
                onStop={stop}
              />
            )}
            <Steps steps={result?.saved_at ? result.steps : run.steps} running={running} onClause={openClause}>
              {run.state === "done" && <Cost answer={run.answer} />}
            </Steps>
          </div>
        )}

        <div hidden={running}>
          <QuestionForm
            draft={draft}
            onChange={change}
            contracts={contracts}
            disabled={!ready || running}
            followUp={run.state === "done"}
            budget={budget}
            upload={<UploadPdf upload={upload} disabled={!ready} />}
            textRef={text}
            onAsk={() => void askDraft()}
            onOpenContract={openContract}
          />
        </div>
      </div>

      {welcome && contracts.length > 0 && <SamplePage contracts={contracts} onTry={tryExample} />}
      {target && (
        <DocumentPane
          target={target}
          contracts={contracts}
          onBack={
            run.state === "done" ? () => scrollToElement(conversation.current) : undefined
          }
        />
      )}
      {run.state === "idle" && draft.text === "" && (
        <Examples scope={draft.scope} contracts={contracts} onPick={tryExample} />
      )}
      {drop.dragging && (
        <p className="drop-here" aria-hidden="true">
          Drop your PDF to read it here
        </p>
      )}
    </main>
  );
}

function Cost({ answer }: { answer: Answer }) {
  if (answer.saved_at) return <p className="hint">I saved this earlier, so it cost nothing this time.</p>;
  const turns = answer.verification?.agent_turns ?? 0;
  return (
    <p className="hint">
      Took {(answer.latency_ms / 1000).toFixed(1)} seconds and cost ${answer.cost_usd.toFixed(4)}
      {turns > 0 && `, with ${turns} research ${turns === 1 ? "turn" : "turns"}`}.
    </p>
  );
}

function scrollToElement(element: Element | null) {
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  element?.scrollIntoView({ behavior: still ? "auto" : "smooth" });
}

/** On a narrow screen the contract is below the answer, so opening a source goes to it. */
function revealDocument() {
  if (matchMedia("(max-width: 60rem)").matches)
    requestAnimationFrame(() => scrollToElement(document.querySelector(".document")));
}
