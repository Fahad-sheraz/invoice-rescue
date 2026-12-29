// align: where the parts sit next to each other
export default function PageHeader({ title, text, align = "items-baseline", children }) {
  return (
    <header className={`flex flex-wrap justify-between gap-md ${align}`}>
      {/* React puts this in the browser tab. */}
      <title>{`${title} — Invoice Rescue`}</title>
      <div className="flex flex-col gap-xs">
        <h1 className="text-headline-lg">{title}</h1>
        {text && <p className="text-body-md text-on-surface-variant">{text}</p>}
      </div>
      {children}
    </header>
  );
}
