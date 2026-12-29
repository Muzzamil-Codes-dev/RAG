import type {
  Answer,
  Clause,
  Contract,
  Evaluation,
  FirstAnswer,
  Health,
  Highlight,
  ReleaseCheck,
  Step,
  Usage,
} from "./types";

export type Mode = "adaptive" | "baseline";

export async function json<T>(response: Response): Promise<T> {
  if (!response.ok) throw new Error(await problem(response));
  return (await response.json()) as T;
}

export async function problem(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
  } catch {
    // Not JSON: fall through to the status.
  }
  return `The server answered with an error (${response.status}).`;
}

export const SIGNED_OUT = "signed-out";

/** Like fetch, but a session that has ended is announced, and App goes back to signing in. */
export async function send(url: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(url, init);
  if (response.status === 401) dispatchEvent(new Event(SIGNED_OUT));
  return response;
}

export const getHealth = () => send("/status").then(json<Health>);
export const getContracts = () => send("/contracts").then(json<Contract[]>);
export const getEvaluation = () => send("/evaluation").then(json<Evaluation>);
export const getUsage = (url: string) => send(url).then(json<Usage>);
export const getReleaseCheck = (url: string) => send(url).then(json<ReleaseCheck>);

export const contractOf = (clauseId: string) => clauseId.split(":", 1)[0] ?? "";
export const clauseLabel = (clauseId: string) => clauseId.slice(clauseId.indexOf(":") + 1);

export const pageUrl = (contractId: string, page: number) => `/contracts/${contractId}/pages/${page}`;

export const getClause = (clauseId: string) =>
  send(`/contracts/${contractOf(clauseId)}/clauses/${encodeURIComponent(clauseId)}`).then(
    json<Clause>,
  );

/** A POST, so that the quote is not part of an address that ends up in a log. */
export const getHighlights = (clauseId: string, quote: string) =>
  send(`/contracts/${contractOf(clauseId)}/highlights`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ clause_id: clauseId, quote }),
  }).then(json<Highlight[]>);

const sendPdf = (path: string, file: File) => {
  const body = new FormData();
  body.append("file", file);
  return send(path, { method: "POST", body });
};

export const uploadContract = (file: File) => sendPdf("/contracts", file).then(json<Contract>);

export interface Estimate {
  title: string;
  pages: number;
  cost_usd: number;
}

export interface WordFile {
  blob: Blob;
  costUsd: number;
  /** Points dropped because they could not be matched to the PDF. */
  leftOut: number;
}

/** What a summary of this PDF would cost. Free. */
export const estimateSummary = (file: File) =>
  sendPdf("/summaries/estimate", file).then(json<Estimate>);

export async function makeSummary(file: File): Promise<WordFile> {
  const response = await sendPdf("/summaries", file);
  if (!response.ok) throw new Error(await problem(response));
  return {
    blob: await response.blob(),
    costUsd: Number(response.headers.get("X-Cost-Usd")),
    leftOut: Number(response.headers.get("X-Left-Out")),
  };
}

/**
 * Ask a question, reporting each step as it happens. `onFirst` gets an answer that is still
 * being checked. Resolves with the final answer, which is a saved one if there is one and
 * `fresh` is not set.
 */
export async function ask(
  request: { question: string; contract_ids: string[]; mode: Mode; fresh?: boolean },
  onStep: (step: Step) => void,
  onFirst: (answer: FirstAnswer) => void,
  signal: AbortSignal,
): Promise<Answer> {
  const response = await send("/ask/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
    signal,
  });
  if (!response.ok || !response.body) throw new Error(await problem(response));
  for await (const { event, data } of readEvents(response.body)) {
    if (event === "step") onStep(data as Step);
    else if (event === "first_answer") onFirst(data as FirstAnswer);
    else if (event === "answer") return data as Answer;
    else if (event === "error") throw new Error((data as { message: string }).message);
  }
  throw new Error("The connection closed before the answer arrived.");
}

/** Server-sent events from a fetch body. EventSource cannot send a POST. */
export async function* readEvents(
  body: ReadableStream<Uint8Array>,
): AsyncGenerator<{ event: string; data: unknown }> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      let end: number;
      while ((end = buffer.indexOf("\n\n")) >= 0) {
        const block = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        let event = "message";
        let data = "";
        for (const line of block.split("\n")) {
          if (line.startsWith("event: ")) event = line.slice(7);
          else if (line.startsWith("data: ")) data += line.slice(6);
        }
        if (data) yield { event, data: JSON.parse(data) as unknown };
      }
      if (done) return;
    }
  } finally {
    reader.releaseLock();
  }
}
