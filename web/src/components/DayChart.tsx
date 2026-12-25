import { useState } from "react";
import type { Usage } from "../lib/types";
import { plural } from "../lib/words";
import { Icon } from "./Icon";

type Day = Usage["by_day"][number];

const format = new Intl.DateTimeFormat("en-GB", {
  weekday: "short",
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});
const dayName = (day: Day) => format.format(new Date(`${day.date}T00:00:00Z`));
const describe = (day: Day) =>
  `${dayName(day)}: ${day.total ? plural(day.total, "question") : "no questions"}` +
  (day.failed ? `, ${day.failed} failed` : "");

/** One bar for each day. The line below names a day, and the table holds every number. */
export function DayChart({ days }: { days: Day[] }) {
  const [picked, setPicked] = useState("");
  const first = days[0];
  const last = days.at(-1);
  if (!first || !last) return null;
  const busiest = days.reduce((a, b) => (b.total > a.total ? b : a));
  const shown = days.find((d) => d.date === picked);
  const share = (n: number, of: number) => ({ height: `${of ? (n / of) * 100 : 0}%` });
  return (
    <figure className="days">
      <figcaption>Questions each day</figcaption>
      <div
        className="day-bars"
        role="img"
        aria-label={`Questions each day. Busiest: ${describe(busiest)}.`}
        onPointerLeave={(e) => e.pointerType === "mouse" && setPicked("")}
      >
        {days.map((day) => (
          <div
            key={day.date}
            data-picked={day.date === picked}
            onPointerEnter={() => setPicked(day.date)}
          >
            <span style={share(day.total, busiest.total)}>
              {day.failed > 0 && <i style={share(day.failed, day.total)} />}
            </span>
          </div>
        ))}
      </div>
      <p className="day-ends" aria-hidden="true">
        <span>{dayName(first)}</span>
        <span>{dayName(last)}</span>
      </p>
      <p className="day-line">{shown ? describe(shown) : `Busiest: ${describe(busiest)}`}</p>
      <details className="options">
        <summary>
          See every day
          <Icon name="down" />
        </summary>
        <table aria-label="Questions each day">
          <thead>
            <tr>
              <th scope="col">Day</th>
              <th scope="col">Questions</th>
              <th scope="col">Failed</th>
            </tr>
          </thead>
          <tbody>
            {days.map((day) => (
              <tr key={day.date}>
                <td>{dayName(day)}</td>
                <td>{day.total}</td>
                <td>{day.failed}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
