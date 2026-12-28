import { useId, type ReactNode } from "react";

interface Props {
  title: string;
  children: ReactNode;
}

/** A titled box on the dashboard. Screen readers can jump to it by its title. */
function Card({ title, children }: Props) {
  const titleId = useId();

  return (
    <section
      aria-labelledby={titleId}
      className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm dark:border-gray-800 dark:bg-gray-900"
    >
      <h2
        id={titleId}
        className="mb-3 text-lg font-semibold text-gray-900 dark:text-gray-100"
      >
        {title}
      </h2>
      {children}
    </section>
  );
}

export default Card;
