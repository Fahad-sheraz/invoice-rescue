import StatusBadge from "./StatusBadge.jsx";

export default function CountCard({ badge, count, text }) {
  return (
    <article className="flex h-full flex-col gap-sm rounded-md border border-outline-variant bg-surface p-lg">
      <header className="flex">
        <StatusBadge label={badge} />
      </header>
      <div className="flex items-baseline gap-sm">
        <span className="text-headline-lg tabular-nums">{count.toLocaleString("en-US")}</span>
        <span className="text-body-sm text-on-surface-variant">{text}</span>
      </div>
    </article>
  );
}

export function CountCards({ label, children }) {
  return (
    <section aria-label={label} className="grid grid-cols-2 items-stretch gap-lg lg:grid-cols-4">
      {children}
    </section>
  );
}
