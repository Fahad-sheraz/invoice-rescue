import { Link } from "react-router";

import DataTable from "../components/DataTable.jsx";
import EmptyNote from "../components/EmptyNote.jsx";
import Loaded from "../components/Loaded.jsx";
import Money from "../components/Money.jsx";
import PageBody from "../components/PageBody.jsx";
import PageHeader from "../components/PageHeader.jsx";
import { formatMoney, plural } from "../format.js";
import useLoad from "../useLoad.js";

export default function DashboardPage() {
  const load = useLoad("dashboard/");
  return (
    <PageBody>
      <PageHeader title="Dashboard" />
      <Loaded load={load}>{(totals) => <Totals totals={totals} />}</Loaded>
    </PageBody>
  );
}

function Totals({ totals }) {
  const isEmpty = totals.net.count + totals.pending.count + totals.cancelled.count === 0;
  return (
    <>
      <section aria-label="Financial summary" className="grid grid-cols-1 items-stretch gap-lg lg:grid-cols-4">
        <TotalCard title="Net collected" total={totals.net} filters={{ status: "net" }} isMain />
        <TotalCard title="Total paid" total={totals.paid} filters={{ status: "paid" }} />
        <TotalCard title="Refunds" total={totals.refunded} filters={{ status: "refunded" }} />
        <TotalCard title="Pending" total={totals.pending} filters={{ status: "pending" }} />
      </section>

      <p className="text-body-sm text-on-surface-variant tabular-nums">
        <Link to={invoicesLink({ status: "cancelled" })} className="hover:text-on-surface hover:underline">
          Cancelled {formatMoney(totals.cancelled.amount)} is not counted.
        </Link>
      </p>

      {isEmpty ? (
        <EmptyNote>
          There are no invoices yet.{" "}
          <Link to="/import" className="text-primary underline">
            Import a CSV file
          </Link>{" "}
          to start.
        </EmptyNote>
      ) : (
        <>
          <NetTable
            title="Net by payment method"
            firstColumn="Method"
            rows={totals.by_method}
            name={(row) => row.method}
            filters={(row) => ({ status: "net", method: row.method })}
          />
          <NetTable
            title="Net by month"
            firstColumn="Month"
            rows={totals.by_month}
            name={(row) => row.name}
            filters={(row) => ({ status: "net", month: row.month })}
          />
        </>
      )}
    </>
  );
}

// The Invoices page reads these filters from its address, so it shows exactly the same invoices.
function invoicesLink(filters) {
  return `/invoices?${new URLSearchParams(filters)}`;
}

function ViewInvoices({ filters, about }) {
  return (
    <Link
      to={invoicesLink(filters)}
      aria-label={`View invoices: ${about}`}
      className="text-label-md text-primary hover:underline"
    >
      View invoices
    </Link>
  );
}

function TotalCard({ title, total, filters, isMain = false }) {
  return (
    <article className="flex h-full flex-col justify-between gap-md rounded-md border border-outline-variant bg-surface p-lg">
      <div className="flex flex-col gap-xs">
        <h2 className="text-label-md text-on-surface-variant">{title}</h2>
        <span className={`tabular-nums ${isMain ? "text-headline-lg" : "text-headline-md"}`}>
          {formatMoney(total.amount)}
        </span>
        {/* The design shows no count for the main number. It is in the list behind the link. */}
        {!isMain && (
          <span className="text-body-sm text-on-surface-variant tabular-nums">{plural(total.count, "invoice")}</span>
        )}
      </div>
      <ViewInvoices filters={filters} about={title} />
    </article>
  );
}

function NetTable({ title, firstColumn, rows, name, filters }) {
  const columns = [
    { label: firstColumn, cell: name },
    { label: "Net amount", style: "amount", right: true, cell: (row) => <Money amount={row.amount} /> },
    {
      label: "Invoices",
      style: "plain",
      right: true,
      cell: (row) => <ViewInvoices filters={filters(row)} about={name(row)} />,
    },
  ];
  return (
    <section aria-label={title} className="flex flex-col gap-sm">
      <h2 className="text-title-md">{title}</h2>
      {rows.length === 0 ? (
        <EmptyNote>There are no paid or refunded invoices yet.</EmptyNote>
      ) : (
        <DataTable columns={columns} rows={rows} rowKey={name} />
      )}
    </section>
  );
}
