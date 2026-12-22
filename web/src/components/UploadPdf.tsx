import { useRef, useState } from "react";
import { uploadContract } from "../lib/api";
import type { Contract } from "../lib/types";
import { Icon } from "./Icon";

const MAX_MB = 20;

export interface Upload {
  busy: boolean;
  error: string;
  send: (files: FileList | null) => Promise<void>;
}

/** Sending a PDF, shared by the file button and by dropping a file on the page. */
export function useUpload(onUploaded: (contract: Contract) => void): Upload {
  const [state, setState] = useState({ busy: false, error: "" });
  const send = async (files: FileList | null) => {
    const file = files?.[0];
    if (!file || state.busy) return;
    const problem = refuse(files);
    if (problem) return setState({ busy: false, error: problem });
    setState({ busy: true, error: "" });
    try {
      onUploaded(await uploadContract(file));
      setState({ busy: false, error: "" });
    } catch (error) {
      setState({ busy: false, error: (error as Error).message });
    }
  };
  return { ...state, send };
}

/** Problems worth catching before a long upload. The server checks everything else. */
export function refuse(files: FileList): string {
  const file = files[0]!;
  if (files.length > 1) return "Please add one PDF at a time.";
  if (file.type !== "application/pdf" && !/\.pdf$/i.test(file.name))
    return `${file.name} is not a PDF. Save it as a PDF and try again.`;
  if (file.size > MAX_MB * 1024 * 1024) return `${file.name} is larger than ${MAX_MB} MB.`;
  return "";
}

export function UploadPdf({ upload, disabled }: { upload: Upload; disabled: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <div className="upload">
      <button
        type="button"
        className="soft-button"
        disabled={disabled || upload.busy}
        aria-describedby="upload-help"
        onClick={() => input.current?.click()}
      >
        <Icon name="upload" />
        {upload.busy ? "Reading your PDF…" : "Use your own PDF"}
      </button>
      <p id="upload-help">
        Or drop it here. Up to {MAX_MB} MB and 200 pages, with selectable text. Its text is sent to
        OpenAI when you ask a question.
      </p>
      <input
        ref={input}
        type="file"
        accept="application/pdf"
        hidden
        aria-label="Contract PDF"
        onChange={(e) => {
          const field = e.target;
          // Cleared afterwards, so the same file can be chosen again.
          void upload.send(field.files).finally(() => (field.value = ""));
        }}
      />
      {upload.error && (
        <p className="problem" role="alert">
          {upload.error}
        </p>
      )}
    </div>
  );
}
