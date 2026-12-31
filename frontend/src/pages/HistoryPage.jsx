import { useState } from "react";
import { useSearchParams } from "react-router";

import DataTable from "../components/DataTable.jsx";
import DownloadButton from "../components/DownloadButton.jsx";
import EmptyNote from "../components/EmptyNote.jsx";
import Loaded from "../components/Loaded.jsx";
import PageBody from "../components/PageBody.jsx";
import Pagination from "../components/Pagination.jsx";
import { TablePlaceholder } from "../components/Placeholder.jsx";
import RequestError from "../components/RequestError.jsx";
import Tabs from "../components/Tabs.jsx";
import useLoad from "../hooks/useLoad.js";
import usePageNumber from "../hooks/usePageNumber.js";

const TABS = [
  { value: "imports", label: "Imports" },
  { value: "changes", label: "Changes" },
];

const CHANGE_COLUMNS = [
  { label: "Date and time", style: "muted", cell: (row) => row.changed_at },
  { label: "Invoice", style: "code", cell: (row) => row.invoice_no },
  { label: "Field", cell: (row) => row.field },
  { label: "Old value", cell: (row) => row.old_value },
  { label: "New value", cell: (row) => row.new_value },
  { label: "Changed by", cell: (row) => row.changed_by },
  { label: "Note", style: "muted", cell: (row) => row.note },
];

export default function HistoryPage() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") === "changes" ? "changes" : "imports";
  const [failed, setFailed] = useState(null); // the properties for <RequestError>

  function importColumns() {
    return [
      { label: "File", style: "code", cell: (row) => row.file_name },
      { label: "Date and time", style: "muted", cell: (row) => row.created_at },
      ...["Imported", "Skipped", "Conflicts", "Rejected"].map((label) => ({
        label,
        style: "amount",
        right: true,
        cell: (row) => row[label.toLowerCase()].toLocaleString("en-US"),
      })),
      { label: "Error report", style: "plain", right: true, cell: errorReport },
    ];
  }

  function errorReport(row) {
    if (row.rejected === 0) return <span className="text-body-sm text-on-surface-variant">No errors</span>;
    return (
      <DownloadButton asLink path={`imports/${row.id}/errors/`} onError={setFailed}>
        Download
      </DownloadButton>
    );
  }

  return (
    <PageBody>
      <header className="flex flex-col gap-md">
        <title>History — Invoice Rescue</title>
        <h1 className="text-headline-lg">History</h1>
        <Tabs label="History sections" tabs={TABS} current={tab} onChange={(value) => setParams({ tab: value })} />
      </header>
      <RequestError {...failed} />

      {/* The key makes React start fresh for the other tab, so old rows never show in the wrong table. */}
      {tab === "imports" ? (
        <HistoryTable key="imports" path="imports/" columns={importColumns()} empty="There are no imports yet." />
      ) : (
        <HistoryTable key="changes" path="changes/" columns={CHANGE_COLUMNS} empty="Nothing was changed yet." />
      )}
    </PageBody>
  );
}

function HistoryTable({ path, columns, empty }) {
  const [page, setPage] = usePageNumber();
  const load = useLoad(`${path}?page=${page}`);
  return (
    <Loaded load={load} placeholder={<TablePlaceholder columns={columns} />}>
      {(list) =>
        list.rows.length === 0 ? (
          <EmptyNote>{empty}</EmptyNote>
        ) : (
          <>
            <DataTable columns={columns} rows={list.rows} rowKey={(row) => row.id} />
            <Pagination page={list.page} pages={list.pages} onChange={setPage} />
          </>
        )
      }
    </Loaded>
  );
}
