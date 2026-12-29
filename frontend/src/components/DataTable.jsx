const STYLES = {
  text: "text-body-sm text-on-surface",
  muted: "text-body-sm text-on-surface-variant tabular-nums",
  code: "font-mono text-mono-sm text-on-surface",
  rowNumber: "font-mono text-mono-sm text-on-surface-variant tabular-nums",
  amount: "text-body-sm text-on-surface tabular-nums",
  error: "text-body-sm text-on-rejected-container",
  warning: "text-body-sm text-on-warning-container",
  plain: "",
};

// One table for every page.
// columns: [{ label, cell: (row) => what to show, style, right, width }]
export default function DataTable({ columns, rows, rowKey, isSelected = () => false }) {
  return (
    <div className="overflow-x-auto rounded-md border border-outline-variant bg-surface">
      <table className="w-full border-collapse text-left">
        <thead className="border-b border-outline-variant bg-surface-container-low">
          <tr>
            {columns.map((column) => (
              <th
                key={column.label}
                scope="col"
                className={`px-md py-sm text-label-md text-on-surface-variant ${side(column)} ${column.width ?? ""}`}
              >
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-outline-variant">
          {rows.map((row) => (
            <tr
              key={rowKey(row)}
              className={isSelected(row) ? "bg-surface-container-low" : "hover:bg-surface-container-low"}
            >
              {columns.map((column) => (
                <td
                  key={column.label}
                  className={`px-md py-sm ${STYLES[column.style ?? "text"]} ${side(column)}`}
                >
                  {column.cell(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function side(column) {
  return column.right ? "text-right" : "";
}
