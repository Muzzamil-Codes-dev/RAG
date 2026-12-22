import { useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { ask, getContracts } from "../lib/api";
import { nameOf } from "../lib/contracts";
import type { Answer, Citation, Contract, Health, Step } from "../lib/types";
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

interface Asked {
  question: string;
  contractIds: string[];
  steps: Step[];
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

  const start = async () => {
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    const asked: Asked = {
      question: draft.text.trim(),
      contractIds: contractIdsOf(draft),
      steps: [],
    };
    setRun({ state: "running", ...asked });
    try {
      const answer = await ask(
        {
          question: asked.question,
          contract_ids: asked.contractIds,
          mode: draft.firstAnswerOnly ? "baseline" : "adaptive",
        },
        (step) => {
          if (controller.signal.aborted) return;
          asked.steps = [...asked.steps, step];
          setRun({ state: "running", ...asked });
        },
        controller.signal,
      );
      setRun({ state: "done", ...asked, answer });
      change({ text: "" });
      const first = answer.claims[0]?.citations[0];
      if (first) setTarget({ kind: "quote", ...first });
    } catch (error) {
      if (controller.signal.aborted) return;
      setRun({ state: "failed", ...asked, message: (error as Error).message });
    } finally {
      onSpent();
    }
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
            {run.state === "running" && (
              <Working
                steps={run.steps}
                asked={{
                  allContracts: run.contractIds.length === 0,
                  firstAnswerOnly: draft.firstAnswerOnly,
                }}
                onStop={stop}
              />
            )}
            {run.state === "failed" && (
              <div className="failed" role="alert">
                <p>{run.message}</p>
                <p>Your question is still below, so you can try again.</p>
              </div>
            )}
            {run.state === "done" && (
              <AnswerView
                question={run.question}
                answer={run.answer}
                contracts={contracts}
                selected={target?.kind === "quote" ? target : null}
                onCitation={openCitation}
                onClause={openClause}
                onAskAnother={askAnother}
              />
            )}
            <Steps steps={run.steps} running={running} onClause={openClause}>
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
            onAsk={() => void start()}
            onOpenContract={openContract}
          />
        </div>
      </div>

      {welcome && contracts.length > 0 && <SamplePage onTry={tryExample} />}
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
