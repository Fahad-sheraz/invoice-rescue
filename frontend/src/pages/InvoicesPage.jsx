import { useCallback, useState } from "react";
import { useSearchParams } from "react-router";

import DataTable from "../components/DataTable.jsx";
import DownloadButton from "../components/DownloadButton.jsx";
import EmptyNote from "../components/EmptyNote.jsx";
import Loaded from "../components/Loaded.jsx";
import Money from "../components/Money.jsx";
import PageBody from "../components/PageBody.jsx";
import PageHeader from "../components/PageHeader.jsx";
import Pagination from "../components/Pagination.jsx";
import { GreyBox, TablePlaceholder } from "../components/Placeholder.jsx";
import RequestError from "../components/RequestError.jsx";
import SearchBox from "../components/SearchBox.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { formatDate } from "../utils/format.js";
import useLoad from "../hooks/useLoad.js";

const STATUSES = [
  { value: "paid", name: "Status: Paid" },
  { value: "pending", name: "Status: Pending" },
  { value: "refunded", name: "Status: Refunded" },
  { value: "cancelled", name: "Status: Cancelled" },
  { value: "net", name: "Status: Net collected" },
];

const COLUMNS = [
  { label: "Invoice", style: "code", cell: (row) => row.invoice_no },
  { label: "Customer", cell: (row) => row.customer_name },
  {
    label: "Phone",
    style: "muted",
    cell: (row) => row.phone || <span className="text-on-warning-container">Missing</span>,
  },
  { label: "Date", style: "muted", cell: (row) => formatDate(row.invoice_date) },
  { label: "Amount", style: "amount", right: true, cell: (row) => <Money amount={row.amount} /> },
  { label: "Method", cell: (row) => row.payment_method },
  {
    label: "Status",
    style: "plain",
    cell: (row) => (
      <StatusBadge label={row.status[0].toUpperCase() + row.status.slice(1)} className="text-label-sm" />
    ),
  },
];

export default function InvoicesPage() {
  // All filters live in the web address. So the links from the dashboard work,
  // and also the Back button, a page refresh and a bookmark.
  const [params, setParams] = useSearchParams();
  const load = useLoad(`invoices/?${params}`);
  const [failed, setFailed] = useState(null); // the properties for <RequestError>
  const choices = load.data?.choices ?? { methods: [], months: [] };

  const change = useCallback(
    (name, value) => {
      setParams((current) => {
        const next = new URLSearchParams(current);
        if (value) next.set(name, value);
        else next.delete(name);
        if (name !== "page") next.delete("page"); // another filter starts at page 1 again
        return next;
      });
    },
    [setParams],
  );
  const changeSearch = useCallback((text) => change("search", text), [change]);

  function filterProps(name) {
    return { value: params.get(name) ?? "", onChange: (value) => change(name, value) };
  }

  return (
    <PageBody width="max-w-6xl" gap="gap-lg">
      <PageHeader title="Invoices" align="items-center">
        <DownloadButton path={`invoices/export/?${params}`} disabled={!load.data?.count} onError={setFailed}>
          Export clean CSV
        </DownloadButton>
      </PageHeader>
      <RequestError {...failed} />

      <section aria-label="Search and filters" className="flex flex-wrap items-center gap-md">
        <SearchBox
          label="Search invoice, customer or phone"
          value={params.get("search") ?? ""}
          onSearch={changeSearch}
        />
        <FilterSelect label="Status" choices={STATUSES} {...filterProps("status")} />
        <FilterSelect
          label="Payment method"
          choices={choices.methods.map((method) => ({ value: method, name: method }))}
          {...filterProps("method")}
        />
        <FilterSelect label="Month" choices={choices.months} {...filterProps("month")} />
      </section>

      <Loaded load={load} placeholder={<ListPlaceholder />}>
        {(list) => (
          <div aria-busy={load.isLoading} className={`flex flex-col gap-lg ${load.isLoading ? "opacity-60" : ""}`}>
            <div className="flex items-center justify-between gap-md rounded-md border border-outline-variant bg-surface-container-low px-lg py-sm">
              <span role="status" className="text-body-sm tabular-nums">
                {list.summary}
              </span>
              {params.size > 0 && (
                <button
                  type="button"
                  onClick={() => setParams({})}
                  className="text-label-md text-on-surface-variant underline hover:text-on-surface"
                >
                  Clear
                </button>
              )}
            </div>
            {list.rows.length === 0 ? (
              <EmptyNote>No invoices found.</EmptyNote>
            ) : (
              <DataTable columns={COLUMNS} rows={list.rows} rowKey={(row) => row.id} />
            )}
            <Pagination page={list.page} pages={list.pages} onChange={(page) => change("page", page)} />
          </div>
        )}
      </Loaded>
    </PageBody>
  );
}

function ListPlaceholder() {
  return (
    <div className="flex flex-col gap-lg">
      <div className="rounded-md border border-outline-variant bg-surface-container-low px-lg py-sm">
        <GreyBox className="w-64" />
      </div>
      <TablePlaceholder columns={COLUMNS} />
    </div>
  );
}

function FilterSelect({ label, choices, value, onChange }) {
  // A link can hold a value that is not in the list, for example "cheque" instead of "Cheque".
  const isKnown = value === "" || choices.some((choice) => choice.value === value);
  return (
    <select
      aria-label={`Filter by ${label}`}
      value={value}
      onChange={(event) => onChange(event.target.value)}
      className="field select text-body-sm"
    >
      <option value="">{label}</option>
      {choices.map((choice) => (
        <option key={choice.value} value={choice.value}>
          {choice.name}
        </option>
      ))}
      {!isKnown && <option value={value}>{value}</option>}
    </select>
  );
}
