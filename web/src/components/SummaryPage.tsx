import { useEffect, useRef, useState } from "react";
import { estimateSummary, makeSummary, type Estimate, type WordFile } from "../lib/api";
import { useFileDrop } from "../lib/useFileDrop";
import { Icon } from "./Icon";
import { refuse } from "./UploadPdf";

type Stage =
  | { at: "empty"; error?: string }
  | { at: "reading" }
  | { at: "ready"; file: File; about: Estimate; error?: string }
  | { at: "writing"; file: File; about: Estimate }
  | { at: "done"; about: Estimate; word: WordFile; url: string };

interface Props {
  ready: boolean;
  onSpent: () => void;
}

/** A PDF in, a Word summary out. The cost is shown before anything is spent. */
export function SummaryPage({ ready, onSpent }: Props) {
  const [stage, setStage] = useState<Stage>({ at: "empty" });
  const input = useRef<HTMLInputElement>(null);
  const card = useRef<HTMLDivElement>(null);
  const busy = stage.at === "reading" || stage.at === "writing";
  const url = stage.at === "done" ? stage.url : "";

  useEffect(() => () => void (url && URL.revokeObjectURL(url)), [url]);
  useEffect(() => {
    // The button that was pressed is gone, so the focus moves on to what replaced it.
    if (stage.at !== "empty") card.current?.focus();
  }, [stage.at]);

  const open = async (files: FileList | null) => {
    const file = files?.[0];
    if (!file || busy) return;
    const problem = refuse(files);
    if (problem) return setStage({ at: "empty", error: problem });
    setStage({ at: "reading" });
    try {
      setStage({ at: "ready", file, about: await estimateSummary(file) });
    } catch (error) {
      setStage({ at: "empty", error: (error as Error).message });
    }
  };

  const write = async (file: File, about: Estimate) => {
    setStage({ at: "writing", file, about });
    try {
      const word = await makeSummary(file);
      setStage({ at: "done", about, word, url: URL.createObjectURL(word.blob) });
    } catch (error) {
      setStage({ at: "ready", file, about, error: (error as Error).message });
    } finally {
      onSpent();
    }
  };

  const choose = () => input.current?.click();
  const drop = useFileDrop((files) => void open(files), ready && !busy);
  const error = "error" in stage ? stage.error : undefined;

  return (
    <main className="summary" {...drop.handlers}>
      <div className="greeting">
        <h1>Turn a PDF into a short Word summary</h1>
        <p>One or two pages with the key facts, the main points and where to find them.</p>
      </div>

      <div ref={card} className="summary-card" data-at={stage.at} tabIndex={-1}>
        {stage.at === "empty" && (
          <>
            <Icon name="upload" />
            <h2>Drop your PDF here</h2>
            <button type="button" className="primary" disabled={!ready} onClick={choose}>
              Choose a PDF
            </button>
            <p className="hint">
              Up to 20 MB and 200 pages, with selectable text. You will see the cost first.
            </p>
          </>
        )}
        {stage.at === "reading" && (
          <>
            <Sheet writing />
            <p role="status">Having a first look at your PDF</p>
          </>
        )}
        {(stage.at === "ready" || stage.at === "writing" || stage.at === "done") && (
          <>
            <Sheet writing={stage.at === "writing"} finished={stage.at === "done"} />
            <h2>{stage.about.title}</h2>
            <p className="hint">{pages(stage.about.pages)}</p>
          </>
        )}
        {stage.at === "ready" && (
          <>
            <p>
              A summary will cost about <strong>{dollars(stage.about.cost_usd)}</strong>. The text
              is sent to OpenAI, and I do not keep your PDF.
            </p>
            <div className="answer-actions">
              <button
                type="button"
                className="primary"
                onClick={() => void write(stage.file, stage.about)}
              >
                {error ? "Try again" : "Make my summary"}
              </button>
              <button type="button" className="soft-button" onClick={choose}>
                Choose another
              </button>
            </div>
          </>
        )}
        {stage.at === "writing" && (
          <p role="status">Reading it all and writing your summary. This takes about ten seconds.</p>
        )}
        {stage.at === "done" && (
          <>
            <p role="status">Your summary is ready. It cost {dollars(stage.word.costUsd)}.</p>
            {stage.word.leftOut > 0 && (
              <p className="hint">
                I left out {stage.word.leftOut} {stage.word.leftOut === 1 ? "point" : "points"}{" "}
                that I could not match to the PDF.
              </p>
            )}
            <div className="answer-actions">
              <a
                className="primary"
                href={stage.url}
                download={`${stage.about.title} summary.docx`}
              >
                <Icon name="page" />
                Download the Word file
              </a>
              <button type="button" className="soft-button" onClick={choose}>
                Summarise another PDF
              </button>
            </div>
          </>
        )}
        {error && (
          <p className="problem" role="alert">
            {error}
          </p>
        )}
      </div>

      <input
        ref={input}
        type="file"
        accept="application/pdf"
        hidden
        aria-label="PDF to summarise"
        onChange={(e) => {
          const field = e.target;
          // Cleared afterwards, so the same file can be chosen again.
          void open(field.files).finally(() => (field.value = ""));
        }}
      />
      {drop.dragging && (
        <p className="drop-here" aria-hidden="true">
          Drop your PDF to summarise it
        </p>
      )}
    </main>
  );
}

const LINES = 7;

/** The small page from the Ask screen: it fills in while the summary is being written. */
function Sheet({ writing = false, finished = false }: { writing?: boolean; finished?: boolean }) {
  return (
    <div className="mini-page" data-writing={writing} aria-hidden="true">
      {Array.from({ length: LINES }, (_, i) => (
        <i
          key={i}
          data-state={finished ? "done" : writing ? "now" : "next"}
          style={{ animationDelay: `${i * 180}ms` }}
        />
      ))}
    </div>
  );
}

const pages = (n: number) => `${n} ${n === 1 ? "page" : "pages"}`;
const dollars = (usd: number) => `$${Math.max(usd, 0.01).toFixed(2)}`;
