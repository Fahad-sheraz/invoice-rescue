import { startTransition, useState } from "react";
import { Navigate, useNavigate, useOutletContext } from "react-router";

import { postJson } from "../utils/api.js";
import Alert from "../components/Alert.jsx";
import Button from "../components/Button.jsx";
import CountCard, { CountCards } from "../components/CountCard.jsx";
import DataTable from "../components/DataTable.jsx";
import Icon from "../components/Icon.jsx";
import PageBody from "../components/PageBody.jsx";
import PageHeader from "../components/PageHeader.jsx";
import RequestError from "../components/RequestError.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { formatDate, formatMoney, plural } from "../utils/format.js";

const ROW = { label: "Row", style: "rowNumber", width: "w-20", cell: (row) => row.row_number };
const INVOICE = {
  label: "Invoice",
  style: "code",
  width: "w-32",
  cell: (row) => row.invoice_no || <i className="text-on-surface-variant">blank</i>,
};
const CUSTOMER = { label: "Customer", width: "w-48", cell: (row) => row.customer_name };

const REJECTED_COLUMNS = [ROW, INVOICE, CUSTOMER, { label: "Reason", style: "error", cell: (row) => row.message }];
const WARNING_COLUMNS = [ROW, INVOICE, CUSTOMER, { label: "Warning", style: "warning", cell: (row) => row.message }];
const VALID_COLUMNS = [
  ROW,
  INVOICE,
  { ...CUSTOMER, width: "" },
  { label: "Date", style: "muted", width: "w-32", cell: (row) => formatDate(row.invoice_date) },
  { label: "Amount", style: "amount", right: true, width: "w-36", cell: (row) => formatMoney(row.amount) },
];

export default function ImportPreviewPage() {
  const { upload, setUpload } = useOutletContext();
  const navigate = useNavigate();
  const [isSaving, setIsSaving] = useState(false);
  const [problem, setProblem] = useState(null);

  // After a page refresh the browser has forgotten the file, so we ask for it again.
  if (!upload) return <Navigate to="/import" replace state={{ isPreviewClosed: true }} />;
  const { preview, message } = upload;

  // Forget the file and open another page. Both must happen together.
  // Otherwise this page is shown once more without a file, and sends the admin to Import.
  function leave(address, options) {
    startTransition(() => {
      setUpload(null);
      navigate(address, options);
    });
  }

  async function saveImport() {
    setIsSaving(true);
    setProblem(null);
    try {
      // We send the file again, with the counts that the admin sees now. Django checks both.
      const form = new FormData();
      form.append("file", upload.file);
      Object.entries(preview.counts).forEach(([name, count]) => form.append(name, count));
      const saved = await postJson("imports/", form);
      // replace: the Back button must not open this preview again
      leave(`/import/result/${saved.id}`, { replace: true });
    } catch (newProblem) {
      setIsSaving(false);
      if (newProblem.data.preview) {
        setUpload({ ...upload, preview: newProblem.data.preview, message: newProblem.message });
        window.scrollTo(0, 0);
      } else {
        setProblem(newProblem);
      }
    }
  }

  return (
    <>
      <PageBody>
        <PageHeader title="Check before importing">
          <FileNote preview={preview} />
        </PageHeader>

        {message && <Alert kind="error">{message}</Alert>}
        <Alert>Nothing has been saved yet.</Alert>
        {preview.empty_lines > 0 && (
          <Alert>{plural(preview.empty_lines, "empty line")} in the file. They are not invoices, so we ignore them.</Alert>
        )}
        {preview.extra_columns.length > 0 && (
          <Alert>We do not know these columns, so they are not imported: {preview.extra_columns.join(", ")}.</Alert>
        )}

        <CountCards label="Import summary counts">
          <CountCard badge="Valid" count={preview.counts.valid} text="Valid" />
          <CountCard badge="Duplicate" count={preview.counts.duplicate} text="Duplicate" />
          <CountCard badge="Conflict" count={preview.counts.conflict} text="Conflict" />
          <CountCard badge="Rejected" count={preview.counts.rejected} text="Rejected" />
        </CountCards>

        <RowsSection title="Rejected" badge="Rejected" rows={preview.rejected} columns={REJECTED_COLUMNS}>
          {plural(preview.rejected.length, "row")}
        </RowsSection>
        <RowsSection title="Warnings" badge="Warning" rows={preview.warnings} columns={WARNING_COLUMNS}>
          {preview.warnings.length === 1
            ? "This row is valid and will be imported"
            : `These ${preview.warnings.length} rows are valid and will be imported`}
        </RowsSection>

        <section
          aria-label="Conflict and duplicate rows"
          className="grid grid-cols-1 items-stretch gap-lg lg:grid-cols-2"
        >
          <RowsCard title="Conflict" rows={preview.conflicts} color="text-on-conflict-container" />
          <RowsCard title="Duplicate" rows={preview.duplicates} color="text-on-duplicate-container" />
        </section>

        <ValidRows rows={preview.valid_rows} />
        {problem?.canTryAgain && (
          // Without an answer we cannot know if Django was faster than the problem.
          <Alert>
            It is possible that this import is already saved. You can safely try again: no invoice is imported twice.
          </Alert>
        )}
        <RequestError problem={problem} onRetry={saveImport} />
      </PageBody>

      <footer className="mt-auto border-t border-outline-variant bg-surface">
        <div className="mx-auto flex w-full max-w-5xl items-center justify-between gap-md px-2xl py-lg">
          <Button look="secondary" disabled={isSaving} onClick={() => leave("/import")}>
            Cancel
          </Button>
          <Button disabled={isSaving} onClick={saveImport}>
            {isSaving ? "Importing…" : importLabel(preview.counts.valid)}
          </Button>
        </div>
      </footer>
    </>
  );
}

function importLabel(validRows) {
  // Without new rows we still save the import, so it is visible in History.
  return validRows === 0 ? "Finish import (0 new records)" : `Import ${plural(validRows, "valid row")}`;
}

function FileNote({ preview }) {
  return (
    <div className="flex items-center gap-sm rounded border border-outline-variant bg-surface-container-low px-md py-xs">
      <Icon name="csv" className="text-body-md text-on-surface-variant" />
      <span className="font-mono text-mono-sm">{preview.file_name}</span>
      <Dot />
      <span className="text-body-sm text-on-surface-variant tabular-nums">{plural(preview.total_rows, "row")}</span>
    </div>
  );
}

function Dot() {
  return (
    <span className="text-on-surface-variant" aria-hidden="true">
      ·
    </span>
  );
}

function SectionTitle({ title, badge }) {
  return (
    <div className="flex items-center gap-sm">
      <h2 className="text-title-md">{title}</h2>
      <StatusBadge label={badge} />
    </div>
  );
}

function RowsSection({ title, badge, rows, columns, children }) {
  if (rows.length === 0) return null;
  return (
    <section aria-label={title} className="flex flex-col gap-sm">
      <div className="flex items-center justify-between gap-md">
        <SectionTitle title={title} badge={badge} />
        <span className="text-body-sm text-on-surface-variant tabular-nums">{children}</span>
      </div>
      <DataTable columns={columns} rows={rows} rowKey={(row) => row.row_number} />
    </section>
  );
}

// Used for conflicts and for duplicates.
function RowsCard({ title, rows, color }) {
  return (
    <article className="flex h-full flex-col gap-sm rounded-md border border-outline-variant bg-surface p-lg">
      <header className="flex items-center justify-between gap-sm">
        <h2 className="text-title-md">{title}</h2>
        <StatusBadge label={title} />
      </header>
      {rows.length === 0 && (
        <p className="border-t border-outline-variant pt-xs text-body-sm text-on-surface-variant">No rows.</p>
      )}
      {rows.map((row) => (
        <div
          key={row.row_number}
          className="flex flex-wrap items-center justify-between gap-sm border-t border-outline-variant pt-xs"
        >
          <div className="flex items-center gap-sm">
            <span className="font-mono text-mono-sm text-on-surface-variant tabular-nums">row {row.row_number}</span>
            <Dot />
            <span className="font-mono text-mono-sm">{row.invoice_no}</span>
            <Dot />
            <span className="text-body-sm">{row.customer_name}</span>
          </div>
          <span className={`text-body-sm tabular-nums ${color}`}>{row.message}</span>
        </div>
      ))}
    </article>
  );
}

function ValidRows({ rows }) {
  const [isOpen, setIsOpen] = useState(false);
  if (rows.length === 0) return null;
  return (
    <section aria-label="Valid rows" className="flex flex-col gap-sm">
      <div className="flex items-center justify-between gap-md rounded-md border border-outline-variant bg-surface-container-low p-lg">
        <SectionTitle title="Valid rows" badge="Valid" />
        <button
          type="button"
          aria-expanded={isOpen}
          onClick={() => setIsOpen(!isOpen)}
          className="inline-flex items-center justify-center gap-sm rounded border border-outline-variant bg-surface px-md py-sm text-label-lg transition-colors duration-100 hover:bg-surface-container focus-visible:ring-2 focus-visible:ring-primary focus-visible:outline-none"
        >
          <Icon name={isOpen ? "expand_less" : "expand_more"} className="text-headline-md text-on-surface-variant" />
          {isOpen ? "Hide" : "Show"} {plural(rows.length, "row")}
        </button>
      </div>
      {isOpen && <DataTable columns={VALID_COLUMNS} rows={rows} rowKey={(row) => row.row_number} />}
    </section>
  );
}
