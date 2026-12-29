// The grey column on the right side of a page.
export default function SidePanel({ label, footer, children }) {
  return (
    <aside
      aria-label={label}
      className="flex min-h-screen w-80 shrink-0 flex-col justify-between border-l border-outline-variant bg-surface-container-low p-xl"
    >
      <div className="flex flex-col gap-xl">{children}</div>
      <footer className="border-t border-outline-variant pt-lg text-body-sm text-on-surface-variant">{footer}</footer>
    </aside>
  );
}
