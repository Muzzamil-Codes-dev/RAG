import { useCallback, useEffect, useRef, useState } from "react";
import { ask, getContracts, type Mode } from "../lib/api";
import type { Answer, Citation, Contract, Step } from "../lib/types";
import { AnswerView } from "./AnswerView";
import { DocumentPane, type Target } from "./DocumentPane";
import { QuestionForm, type Question } from "./QuestionForm";
import { Steps } from "./Steps";

type Run =
  | { state: "idle" }
  | { state: "running"; steps: Step[] }
  | { state: "failed"; steps: Step[]; message: string }
  | { state: "done"; steps: Step[]; answer: Answer };

export function AskPage({ ready, onSpent }: { ready: boolean; onSpent: () => void }) {
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [run, setRun] = useState<Run>({ state: "idle" });
  const [target, setTarget] = useState<Target | null>(null);
  const abort = useRef<AbortController | null>(null);

  useEffect(() => {
    if (ready) getContracts().then(setContracts, () => setContracts([]));
  }, [ready]);
  useEffect(() => () => abort.current?.abort(), []);

  const start = async (question: Question, mode: Mode) => {
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    let steps: Step[] = [];
    setRun({ state: "running", steps });
    try {
      const answer = await ask(
        { question: question.text, contract_ids: question.contractIds, mode },
        (step) => {
          if (controller.signal.aborted) return;
          steps = [...steps, step];
          setRun({ state: "running", steps });
        },
        controller.signal,
      );
      setRun({ state: "done", steps, answer });
      const first = answer.claims[0]?.citations[0];
      if (first) setTarget({ kind: "quote", ...first });
    } catch (error) {
      if (controller.signal.aborted) return;
      setRun({ state: "failed", steps, message: (error as Error).message });
    } finally {
      onSpent();
    }
  };

  const stop = () => {
    abort.current?.abort();
    setRun({ state: "idle" });
  };

  const openCitation = useCallback(({ clause_id, quote }: Citation) => {
    setTarget({ kind: "quote", clause_id, quote });
    revealDocument();
  }, []);
  const openClause = useCallback((clause_id: string) => {
    setTarget({ kind: "clause", clause_id });
    revealDocument();
  }, []);
  const openContract = useCallback(
    (contract_id: string) => setTarget({ kind: "contract", contract_id }),
    [],
  );

  return (
    <main className="workspace">
      <section className="work" aria-label="Question and answer">
        <QuestionForm
          contracts={contracts}
          running={run.state === "running"}
          disabled={!ready}
          onAsk={start}
          onStop={stop}
          onOpenContract={openContract}
          onUploaded={(c) => setContracts((all) => [...all, c])}
        />
        {run.state === "done" && (
          <AnswerView
            answer={run.answer}
            contracts={contracts}
            selected={target?.kind === "quote" ? target : null}
            onCitation={openCitation}
            onClause={openClause}
          />
        )}
        {run.state === "failed" && (
          <p className="failure" role="alert">
            {run.message}
          </p>
        )}
        {run.state !== "idle" && (
          <Steps steps={run.steps} running={run.state === "running"} onClause={openClause} />
        )}
      </section>
      <DocumentPane target={target} contracts={contracts} />
    </main>
  );
}

/** On a narrow screen the contract is below the answer, so opening a source goes to it. */
function revealDocument() {
  if (matchMedia("(max-width: 60rem)").matches)
    requestAnimationFrame(() => document.querySelector(".document")?.scrollIntoView());
}
