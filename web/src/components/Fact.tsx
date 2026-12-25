/** One row of a `dl`: what it is, its value, and a short note if the value needs one. */
export function Fact({ name, value, note }: { name: string; value: string; note?: string }) {
  return (
    <div>
      <dt>{name}</dt>
      <dd>{value}</dd>
      {note && <dd className="fact-note">{note}</dd>}
    </div>
  );
}
