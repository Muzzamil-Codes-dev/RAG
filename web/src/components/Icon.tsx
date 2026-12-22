const PATHS = {
  back: "M15 5l-7 7 7 7",
  check: "M5 12.5l4.5 4.5L19 7.5",
  copy: "M9 9h10v11H9zM15 9V4H5v11h4",
  cross: "M7 7l10 10M17 7L7 17",
  down: "M6 9.5l6 6 6-6",
  half: "M6 12h12",
  next: "M9 5l7 7-7 7",
  page: "M7 3h7l4 4v14H7zM10 11h5M10 15h5",
  question: "M9 9.2a3 3 0 1 1 4.4 2.7c-.9.5-1.4 1-1.4 2.1M12 17.6v.1",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM16 16l4.5 4.5",
  upload: "M12 16V5M7.5 9L12 4.5 16.5 9M5 16v3.5h14V16",
} as const;

export type IconName = keyof typeof PATHS;

/** Decorative: the text or label beside it carries the meaning. */
export function Icon({ name }: { name: IconName }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}
