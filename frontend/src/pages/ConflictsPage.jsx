import { useState } from "react";
import { useOutletContext, useSearchParams } from "react-router";

import { postJson } from "../utils/api.js";
import Alert from "../components/Alert.jsx";
import Button from "../components/Button.jsx";
import DataTable from "../components/DataTable.jsx";
import EmptyNote from "../components/EmptyNote.jsx";
import Loaded from "../components/Loaded.jsx";
import PageBody from "../components/PageBody.jsx";
import Pagination from "../components/Pagination.jsx";
import { GreyBox, TablePlaceholder } from "../components/Placeholder.jsx";
import RequestError from "../components/RequestError.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import Tabs from "../components/Tabs.jsx";
import useLoad from "../hooks/useLoad.js";
import usePageNumber from "../hooks/usePageNumber.js";

// These are always shown. The other details are only shown if they are different.
const ALWAYS_SHOWN = ["amount", "invoice_date", "payment_method", "status"];

export default function ConflictsPage() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") === "resolved" ? "resolved" : "open";
  return (
    // The key makes React start fresh for the other tab.
    <ConflictList key={tab} tab={tab} onChangeTab={(value) => setParams({ tab: value })} />
  );
}

function ConflictList({ tab, onChangeTab }) {
  const { reloadOpenWork } = useOutletContext();
  const [page, setPage] = usePageNumber();
  const load = useLoad(`conflicts/?tab=${tab}&page=${page}`);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(null); // the properties for <RequestError>
  const [isSaving, setIsSaving] = useState(false);

  async function decide(conflict, decision) {
    setIsSaving(true);
    setMessage("");
    setFailed(null);
    try {
      await postJson(`conflicts/${conflict.id}/decision/`, { decision });
      const what = decision === "keep_old" ? "The old version stays" : "The new version is saved";
      setMessage(`${conflict.invoice_no}: ${what}. You can see this in History.`);
    } catch (problem) {
      setFailed({ problem, onRetry: () => decide(conflict, decision) });
    }
    setIsSaving(false);
    load.reload();
    reloadOpenWork();
  }

  const tabs = [
    { value: "open", label: `Open (${load.data?.open_count ?? "…"})` },
    { value: "resolved", label: `Resolved (${load.data?.resolved_count ?? "…"})` },
  ];

  return (
    <PageBody width="max-w-4xl">
      <header className="flex flex-col gap-md">
        <title>Conflicts — Invoice Rescue</title>
        <h1 className="text-headline-lg">Conflicts</h1>
        <Tabs label="Conflict status" tabs={tabs} current={tab} onChange={onChangeTab} />
      </header>
      {message && <Alert kind="success">{message}</Alert>}
      <RequestError {...failed} />

      <Loaded
        load={load}
        placeholder={tab === "open" ? <ConflictPlaceholder /> : <TablePlaceholder columns={RESOLVED_COLUMNS} />}
      >
        {(list) => (
          <>
            {list.rows.length === 0 && (
              <EmptyNote>{tab === "open" ? "There are no open conflicts." : "No conflict was resolved yet."}</EmptyNote>
            )}
            {tab === "open" &&
              list.rows.map((conflict) => (
                <ConflictCard
                  key={conflict.id}
                  conflict={conflict}
                  isSaving={isSaving || load.isLoading}
                  onDecide={(decision) => decide(conflict, decision)}
                />
              ))}
            {tab === "resolved" && list.rows.length > 0 && (
              <DataTable columns={RESOLVED_COLUMNS} rows={list.rows} rowKey={(row) => row.id} />
            )}
            <Pagination page={list.page} pages={list.pages} onChange={setPage} />
          </>
        )}
      </Loaded>
    </PageBody>
  );
}

// The same frame as a conflict: two versions next to each other.
function ConflictPlaceholder() {
  return (
    <div className="flex flex-col gap-lg rounded-md border border-outline-variant bg-surface p-xl">
      <GreyBox className="w-64" />
      <div className="grid grid-cols-1 items-stretch gap-lg md:grid-cols-2">
        <VersionPlaceholder />
        <VersionPlaceholder />
      </div>
      <GreyBox className="w-48" />
    </div>
  );
}

function VersionPlaceholder() {
  return (
    <div className="flex flex-col gap-md rounded-md border border-outline-variant bg-surface-container-low p-lg">
      <GreyBox className="w-20" />
      <GreyBox className="h-6 w-full" />
      <GreyBox className="w-full" />
      <GreyBox className="w-full" />
    </div>
  );
}

function ConflictCard({ conflict, isSaving, onDecide }) {
  const different = conflict.fields.filter((field) => field.is_different);
  const same = ALWAYS_SHOWN.map((name) => conflict.fields.find((field) => field.name === name)).filter(
    (field) => !field.is_different,
  );
  const onlyAmount = different.length === 1 && different[0].name === "amount";

  return (
    <section
      aria-label={`Conflict ${conflict.invoice_no}`}
      className="flex flex-col gap-lg rounded-md border border-outline-variant bg-surface p-xl"
    >
      <header className="flex items-center justify-between gap-md border-b border-outline-variant pb-md">
        <div className="flex items-center gap-md">
          <span className="font-mono text-mono-sm">{conflict.invoice_no}</span>
          <span className="text-on-surface-variant" aria-hidden="true">
            ·
          </span>
          <h2 className="text-title-md">{conflict.customer_name}</h2>
        </div>
        <StatusBadge label="Conflict" />
      </header>

      <div className="grid grid-cols-1 items-stretch gap-lg md:grid-cols-2">
        <Version title="Saved now" source={conflict.old_source} side="old" different={different} same={same} />
        <Version title="From new row" source={conflict.new_source} side="new" different={different} same={same} />
      </div>

      <footer className="flex flex-wrap items-center justify-between gap-md border-t border-outline-variant pt-md">
        <span className="text-body-sm text-on-surface-variant">
          The old {onlyAmount ? "amount stays" : "details stay"} until you choose.
        </span>
        {/* Both buttons look the same, so we do not push the admin to one answer. */}
        <div className="flex items-center gap-md">
          <Button look="secondary" disabled={isSaving} onClick={() => onDecide("keep_old")}>
            Keep old
          </Button>
          <Button look="secondary" disabled={isSaving} onClick={() => onDecide("use_new")}>
            Use new
          </Button>
        </div>
      </footer>
    </section>
  );
}

// side is "old" or "new"
function Version({ title, source, side, different, same }) {
  return (
    <article className="flex h-full min-w-0 flex-col gap-md rounded-md border border-outline-variant bg-surface-container-low p-lg">
      <header className="flex items-center justify-between gap-sm">
        <h3 className="shrink-0 text-label-md">{title}</h3>
        <span className="truncate font-mono text-mono-sm text-on-surface-variant tabular-nums" title={source}>
          {source}
        </span>
      </header>
      {different.map((field) => (
        <div key={field.name} className="flex items-center justify-between gap-sm">
          <span className="text-body-sm text-on-surface-variant">{field.label}</span>
          <mark className="min-w-0 rounded-sm bg-conflict-container px-sm py-xs text-headline-md wrap-anywhere text-on-conflict-container tabular-nums">
            {field[side]}
          </mark>
        </div>
      ))}
      {same.map((field, position) => (
        <div
          key={field.name}
          className={`flex items-center justify-between gap-sm ${
            position === 0 ? "border-t border-outline-variant pt-sm" : ""
          }`}
        >
          <span className="text-body-sm text-on-surface-variant">{field.label}</span>
          <span className="text-body-sm tabular-nums">{field[side]}</span>
        </div>
      ))}
    </article>
  );
}

const RESOLVED_COLUMNS = [
  { label: "Invoice", style: "code", cell: (row) => row.invoice_no },
  { label: "Customer", cell: (row) => row.customer_name },
  { label: "Old", cell: (row) => <Differences conflict={row} side="old" /> },
  { label: "New", cell: (row) => <Differences conflict={row} side="new" /> },
  { label: "Decision", cell: (row) => row.decision },
  { label: "Decided by", cell: (row) => row.decided_by },
  { label: "Date and time", style: "muted", cell: (row) => row.decided_at },
];

function Differences({ conflict, side }) {
  return conflict.fields
    .filter((field) => field.is_different)
    .map((field) => (
      <div key={field.name} className="tabular-nums">
        {field.label}: {field[side]}
      </div>
    ));
}
