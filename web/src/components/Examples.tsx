import examples from "../examples.json";
import { contractName, findContract } from "../lib/contracts";
import type { Contract } from "../lib/types";
import type { Scope } from "./QuestionForm";

export interface Example {
  question: string;
  contract_ids: string[];
}

interface Props {
  scope: Scope;
  contracts: Contract[];
  onPick: (example: Example) => void;
}

export function Examples({ scope, contracts, onPick }: Props) {
  return (
    <section className="examples">
      <h2>Not sure where to start? Try one of these</h2>
      <ul key={scope}>
        {examples.examples[scope].map((example) => {
          const about = example.contract_ids.flatMap((id) => findContract(contracts, id) ?? []);
          return (
            <li key={example.question_id}>
              <button type="button" onClick={() => onPick(example)}>
                <span>{example.question}</span>
                {about.map((c) => (
                  <small key={c.contract_id}>{contractName(c)}</small>
                ))}
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
