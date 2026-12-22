import { useState } from "react";
import { contractOf } from "../lib/api";
import { clauseName, clauseTopic, nameOf } from "../lib/contracts";
import type { Citation, Claim, Contract, FirstAnswer } from "../lib/types";

const FIRST = 6;

interface Props {
  answer: FirstAnswer;
  contracts: Contract[];
  selected: Citation | null;
  onCitation: (citation: Citation) => void;
}

/** The contract's own words behind each claim. Opening one marks it on the page. */
export function Quotes({ answer, contracts, selected, onCitation }: Props) {
  const [all, setAll] = useState(false);
  const { claims } = answer;
  const isOpen = (c: Citation) =>
    selected?.clause_id === c.clause_id && selected.quote === c.quote;
  return (
    <section className="quotes">
      <h3>In the contract's own words</h3>
      <ol>
        {(all ? claims : claims.slice(0, FIRST)).map((claim, i) => (
          <li key={i}>
            {addsSomething(claim, answer.answer) && <p>{claim.text}</p>}
            {claim.citations.map((c) => (
              <button
                key={`${c.clause_id} ${c.quote}`}
                type="button"
                className="quote"
                aria-pressed={isOpen(c)}
                onClick={() => onCitation(c)}
              >
                <q>{c.quote}</q>
                <small>
                  {answer.route !== "single" && (
                    <b>
                      {nameOf(contracts, contractOf(c.clause_id))} ({contractOf(c.clause_id)})
                    </b>
                  )}
                  <ClauseLabel id={c.clause_id} heading={answer.clause_headings[c.clause_id]} />
                </small>
              </button>
            ))}
          </li>
        ))}
      </ol>
      {!all && claims.length > FIRST && (
        <button type="button" className="soft-button" onClick={() => setAll(true)}>
          Show all {claims.length}
        </button>
      )}
    </section>
  );
}

export function ClauseLabel({ id, heading }: { id: string; heading: string | undefined }) {
  const topic = clauseTopic(heading);
  return (
    <span>
      {clauseName(id)}
      {topic && `: ${topic}`}
    </span>
  );
}

/** A claim that repeats the answer or its own quote is not worth printing twice. */
function addsSomething(claim: Claim, answer: string): boolean {
  const plain = (s: string) => s.toLowerCase().replace(/[\s.]+/g, " ").trim();
  const text = plain(claim.text);
  return text !== plain(answer) && !claim.citations.some((c) => plain(c.quote) === text);
}
