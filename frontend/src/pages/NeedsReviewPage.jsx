import { useState } from "react";
import { useOutletContext } from "react-router";

import { postJson } from "../utils/api.js";
import Alert from "../components/Alert.jsx";
import Button from "../components/Button.jsx";
import DataTable from "../components/DataTable.jsx";
import EmptyNote from "../components/EmptyNote.jsx";
import Field from "../components/Field.jsx";
import Loaded from "../components/Loaded.jsx";
import Pagination from "../components/Pagination.jsx";
import { TablePlaceholder } from "../components/Placeholder.jsx";
import RequestError from "../components/RequestError.jsx";
import SidePanel from "../components/SidePanel.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { plural } from "../utils/format.js";
import useLoad from "../hooks/useLoad.js";
import usePageNumber from "../hooks/usePageNumber.js";

function describeProblems(invoice) {
  const problems = [];
  if (invoice.phone_is_missing) problems.push("Phone is missing");
  if (invoice.amount_is_zero) problems.push("Amount is 0");
  return problems.join("; ");
}

export default function NeedsReviewPage() {
  const { reloadOpenWork } = useOutletContext();
  const [page, setPage] = usePageNumber();
  const load = useLoad(`needs-review/?page=${page}`);
  const [message, setMessage] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [isPanelOpen, setIsPanelOpen] = useState(true);

  const rows = load.data?.rows ?? [];
  // Without a choice we show the first invoice. So after a fix the next one is ready.
  const selected = isPanelOpen ? (rows.find((row) => row.id === selectedId) ?? rows[0]) : undefined;

  function select(invoice) {
    setSelectedId(invoice.id);
    setIsPanelOpen(true);
    setMessage("");
  }

  function afterSave(invoice) {
    setMessage(`${invoice.invoice_no} is saved. You can see the change in History.`);
    load.reload();
    reloadOpenWork();
  }

  const columns = [
    { label: "Invoice", style: "code", width: "w-32", cell: (row) => row.invoice_no },
    { label: "Customer", cell: (row) => row.customer_name },
    { label: "Warning", style: "warning", cell: describeProblems },
    {
      label: "Action",
      style: "plain",
      right: true,
      width: "w-24",
      cell: (row) => <FixButton invoice={row} isSelected={row === selected} onClick={() => select(row)} />,
    },
  ];

  return (
    <div className="flex flex-1">
      <div className="flex min-w-0 flex-1 flex-col gap-xl px-2xl py-xl">
        <header className="flex items-center justify-between gap-md">
          <title>Needs Review — Invoice Rescue</title>
          <div className="flex items-center gap-sm">
            <h1 className="text-headline-lg">Needs Review</h1>
            {rows.length > 0 && <StatusBadge label="Warning" />}
          </div>
          {load.data && (
            <span className="text-body-sm text-on-surface-variant tabular-nums">
              {plural(load.data.count, "invoice")}
            </span>
          )}
        </header>
        {message && <Alert kind="success">{message}</Alert>}

        <Loaded load={load} placeholder={<TablePlaceholder columns={columns} />}>
          {(list) =>
            list.rows.length === 0 ? (
              <EmptyNote>Nothing needs a review.</EmptyNote>
            ) : (
              <>
                <DataTable columns={columns} rows={list.rows} rowKey={(row) => row.id} isSelected={(row) => row === selected} />
                <Pagination page={list.page} pages={list.pages} onChange={setPage} />
              </>
            )
          }
        </Loaded>
      </div>

      {selected && (
        // The key gives every invoice its own empty form.
        <FixPanel
          key={`${selected.id} ${describeProblems(selected)}`}
          invoice={selected}
          onSaved={() => afterSave(selected)}
          onCancel={() => setIsPanelOpen(false)}
        />
      )}
    </div>
  );
}

function FixButton({ invoice, isSelected, onClick }) {
  const look = isSelected
    ? "bg-primary text-on-primary"
    : "border border-outline-variant bg-surface hover:bg-surface-container-low";
  return (
    <button
      type="button"
      aria-label={`Fix ${invoice.invoice_no}`}
      onClick={onClick}
      className={`rounded px-md py-xs text-label-md focus-visible:ring-2 focus-visible:ring-primary focus-visible:outline-none ${look}`}
    >
      Fix
    </button>
  );
}

function FixPanel({ invoice, onSaved, onCancel }) {
  const [phone, setPhone] = useState("");
  const [amount, setAmount] = useState("");
  const [reallyZero, setReallyZero] = useState(false);
  const [note, setNote] = useState("");
  const [errors, setErrors] = useState({}); // field name -> message
  const [problem, setProblem] = useState(null);
  const [isSaving, setIsSaving] = useState(false);

  async function save(event) {
    event.preventDefault();
    setIsSaving(true);
    setErrors({});
    setProblem(null);
    try {
      await postJson(`invoices/${invoice.id}/fix/`, { phone, amount, really_zero: reallyZero, note });
      onSaved(); // the button stays disabled until the new list is there
    } catch (newProblem) {
      if (newProblem.data.errors) setErrors(newProblem.data.errors);
      else setProblem(newProblem);
      setIsSaving(false);
    }
  }

  return (
    <SidePanel label={`Fix invoice ${invoice.invoice_no}`} footer="Every fix is saved in History.">
      <header className="flex flex-col gap-xs border-b border-outline-variant pb-md">
        <div className="flex items-center justify-between gap-sm">
          <span className="font-mono text-mono-sm">{invoice.invoice_no}</span>
          <StatusBadge label="Warning" />
        </div>
        <h2 className="text-headline-md wrap-anywhere">{invoice.customer_name}</h2>
        <p className="text-body-sm text-on-warning-container">{describeProblems(invoice)}</p>
      </header>

      {/* noValidate: Django checks the values, with the same rules as an import. */}
      <form className="flex flex-col gap-lg" onSubmit={save} noValidate>
        <RequestError problem={problem} onRetry={save} small />
        {invoice.phone_is_missing && (
          <Field
            id="phone"
            label="Phone"
            type="tel"
            placeholder="+92 300 0000000"
            error={errors.phone}
            value={phone}
            onChange={(event) => setPhone(event.target.value)}
          />
        )}
        {invoice.amount_is_zero && (
          <>
            <Field
              id="amount"
              label="Amount"
              inputMode="decimal"
              placeholder="Rs 1,250.50"
              error={errors.amount}
              disabled={reallyZero}
              value={reallyZero ? "0" : amount}
              onChange={(event) => setAmount(event.target.value)}
            />
            <label className="flex items-center gap-sm text-body-sm">
              <input
                type="checkbox"
                className="size-4 accent-primary"
                checked={reallyZero}
                onChange={(event) => setReallyZero(event.target.checked)}
              />
              Amount is really 0
            </label>
          </>
        )}
        <Field
          as="textarea"
          id="note"
          label="Note"
          rows={3}
          placeholder="Reason for update"
          error={errors.note}
          value={note}
          onChange={(event) => setNote(event.target.value)}
        />

        <div className="flex items-center gap-sm pt-sm">
          <Button type="submit" disabled={isSaving} className="flex-1">
            {isSaving ? "Saving…" : "Save fix"}
          </Button>
          <Button look="secondary" disabled={isSaving} onClick={onCancel}>
            Cancel
          </Button>
        </div>
      </form>
    </SidePanel>
  );
}
