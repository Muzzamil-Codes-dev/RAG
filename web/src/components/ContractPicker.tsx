import { useEffect, useId, useState, type KeyboardEvent } from "react";
import { contractDetail, contractName, findContract } from "../lib/contracts";
import type { Contract } from "../lib/types";
import { Icon } from "./Icon";

interface Props {
  label: string;
  contracts: Contract[];
  value: string;
  onChange: (contractId: string) => void;
}

/** A searchable list of contracts, following the ARIA combobox pattern. */
export function ContractPicker({ label, contracts, value, onChange }: Props) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);

  const selected = findContract(contracts, value);
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = contracts.filter((c) => {
    const text = `${contractName(c)} ${contractDetail(c)} ${c.contract_type}`.toLowerCase();
    return words.every((word) => text.includes(word));
  });
  const groups = [
    { name: "Your uploads", items: matches.filter((c) => c.uploaded) },
    { name: "Public contracts", items: matches.filter((c) => !c.uploaded) },
  ].filter((group) => group.items.length > 0);
  // Arrow keys follow the order on screen.
  const options = groups.flatMap((group) => group.items);
  const optionId = (contract: Contract | undefined) => contract && `${id}-${contract.contract_id}`;
  const activeId = open ? optionId(options[active]) : undefined;

  useEffect(() => {
    if (activeId) document.getElementById(activeId)?.scrollIntoView({ block: "nearest" });
  }, [activeId]);

  const show = () => {
    if (open) return;
    setQuery("");
    const all = [...contracts.filter((c) => c.uploaded), ...contracts.filter((c) => !c.uploaded)];
    setActive(Math.max(0, all.findIndex((c) => c.contract_id === value)));
    setOpen(true);
  };
  const choose = (contract: Contract) => {
    setOpen(false);
    onChange(contract.contract_id);
  };

  const onKeyDown = (e: KeyboardEvent) => {
    if (e.nativeEvent.isComposing) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!open) show();
      else if (options.length > 0) {
        const step = e.key === "ArrowDown" ? 1 : -1;
        setActive((active + step + options.length) % options.length);
      }
    } else if (e.key === "Enter") {
      e.preventDefault(); // Enter here never sends the question.
      const contract = options[active];
      if (!open) show();
      else if (contract) choose(contract);
    } else if (e.key === "Escape" && open) {
      e.preventDefault();
      setOpen(false);
    }
  };

  return (
    <div className="picker">
      <label htmlFor={id}>{label}</label>
      <div className="picker-field">
        <Icon name="search" />
        <input
          id={id}
          type="text"
          role="combobox"
          autoComplete="off"
          aria-autocomplete="list"
          aria-expanded={open}
          aria-controls={`${id}-list`}
          aria-activedescendant={activeId}
          aria-describedby={selected ? `${id}-detail` : undefined}
          placeholder={selected ? contractName(selected) : "Search by company or type"}
          value={open ? query : selected ? contractName(selected) : ""}
          onClick={show}
          onChange={(e) => {
            setOpen(true);
            setQuery(e.target.value);
            setActive(0);
          }}
          onKeyDown={onKeyDown}
          onBlur={() => setOpen(false)}
        />
        <Icon name="down" />
      </div>
      {selected && (
        <p id={`${id}-detail`} className="picker-detail">
          {contractDetail(selected)}
        </p>
      )}
      <div
        className="picker-list"
        hidden={!open}
        // Keeps the focus in the input, so a press on the list or its scrollbar does not close it.
        onMouseDown={(e) => e.preventDefault()}
      >
        <div id={`${id}-list`} role="listbox" aria-label={label}>
          {groups.map((group) => (
            <div key={group.name} role="group" aria-label={group.name}>
              <p aria-hidden="true">{group.name}</p>
              {group.items.map((c) => (
                <div
                  key={c.contract_id}
                  id={optionId(c)}
                  role="option"
                  aria-selected={c.contract_id === value}
                  data-active={optionId(c) === activeId}
                  onClick={() => choose(c)}
                >
                  <span>{contractName(c)}</span>
                  <small>{contractDetail(c)}</small>
                </div>
              ))}
            </div>
          ))}
        </div>
        <p role="status" className="picker-empty">
          {open &&
            options.length === 0 &&
            (contracts.length === 0
              ? "The contracts have not loaded."
              : "No contract matches that. Try a company name, or “supply”.")}
        </p>
      </div>
    </div>
  );
}
