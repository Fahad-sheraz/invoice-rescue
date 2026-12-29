// Shown when a page has nothing to list.
export default function EmptyNote({ children }) {
  return (
    <p className="rounded-md border border-outline-variant bg-surface-container-low p-xl text-center text-body-md text-on-surface-variant">
      {children}
    </p>
  );
}
