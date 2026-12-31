import DataTable from "./DataTable.jsx";

// Grey boxes in the shape of the page. Loaded.jsx shows them while the data is on its way.

export function GreyBox({ className = "" }) {
  return <span aria-hidden="true" className={`block h-4 max-w-full animate-pulse rounded-sm bg-outline-variant ${className}`} />;
}

// The same frame as a card on the dashboard or on the result page.
export function CardPlaceholder() {
  return (
    <div className="flex h-full flex-col gap-md rounded-md border border-outline-variant bg-surface p-lg">
      <GreyBox className="w-20" />
      <GreyBox className="h-6 w-32" />
      <GreyBox className="w-16" />
    </div>
  );
}

// The real table with its real column names, but with a grey box in every cell.
export function TablePlaceholder({ columns }) {
  const greyColumns = columns.map((column) => ({
    ...column,
    cell: () => <GreyBox className={`w-20 ${column.right ? "ml-auto" : ""}`} />,
  }));
  return <DataTable columns={greyColumns} rows={[1, 2, 3, 4, 5]} rowKey={(number) => number} />;
}
