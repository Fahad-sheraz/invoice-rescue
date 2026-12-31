import { useState } from "react";
import { useOutletContext, useParams } from "react-router";

import { ButtonLink } from "../components/Button.jsx";
import CountCard, { CountCards } from "../components/CountCard.jsx";
import DownloadButton from "../components/DownloadButton.jsx";
import Icon from "../components/Icon.jsx";
import Loaded from "../components/Loaded.jsx";
import PageBody from "../components/PageBody.jsx";
import { CardPlaceholder } from "../components/Placeholder.jsx";
import RequestError from "../components/RequestError.jsx";
import useLoad from "../hooks/useLoad.js";
import NotFoundPage from "./NotFoundPage.jsx";

export default function ImportResultPage() {
  const { importId } = useParams();
  const load = useLoad(`imports/${importId}/`);
  if (load.problem?.status === 404) return <NotFoundPage />;
  return (
    <PageBody width="max-w-4xl">
      <header className="flex flex-col gap-xs">
        <title>Import complete — Invoice Rescue</title>
        <div className="flex items-center gap-sm">
          <Icon name="check_circle" className="text-headline-lg text-valid" />
          <h1 className="text-headline-lg">Import complete</h1>
        </div>
        {/* The empty line keeps its height, so nothing jumps when the numbers arrive. */}
        <p className="min-h-5 text-body-md text-on-surface-variant tabular-nums">
          {load.data && `${countRows(load.data)} of ${load.data.total_rows} rows accounted for.`}
        </p>
      </header>
      <Loaded load={load} placeholder={<ResultPlaceholder />}>
        {(result) => <Result result={result} />}
      </Loaded>
    </PageBody>
  );
}

function countRows(result) {
  return result.imported + result.skipped + result.conflicts + result.rejected;
}

function ResultPlaceholder() {
  return (
    <div className="grid grid-cols-2 items-stretch gap-lg lg:grid-cols-4">
      <CardPlaceholder />
      <CardPlaceholder />
      <CardPlaceholder />
      <CardPlaceholder />
    </div>
  );
}

function Result({ result }) {
  const { openWork } = useOutletContext();
  const [failed, setFailed] = useState(null); // the properties for <RequestError>

  return (
    <>
      <CountCards label="Import result counts">
        <CountCard badge="Valid" count={result.imported} text="imported" />
        <CountCard
          badge="Duplicate"
          count={result.skipped}
          text={result.skipped === 1 ? "duplicate skipped" : "duplicates skipped"}
        />
        <CountCard badge="Conflict" count={result.conflicts} text={result.conflicts === 1 ? "conflict" : "conflicts"} />
        <CountCard badge="Rejected" count={result.rejected} text="rejected" />
      </CountCards>

      <section
        aria-label="Next actions"
        className="flex flex-wrap items-center gap-md border-t border-outline-variant pt-md"
      >
        {result.rejected > 0 && (
          <DownloadButton look="secondary" path={`imports/${result.id}/errors/`} onError={setFailed}>
            Download error report
          </DownloadButton>
        )}
        {openWork?.conflicts > 0 && (
          <ButtonLink look="secondary" to="/conflicts">
            {openWork.conflicts === 1 ? "Resolve conflict" : `Resolve ${openWork.conflicts} conflicts`}
          </ButtonLink>
        )}
        {openWork?.needs_review > 0 && (
          <ButtonLink look="secondary" to="/needs-review">
            {openWork.needs_review === 1 ? "Review 1 invoice" : `Review ${openWork.needs_review} invoices`}
          </ButtonLink>
        )}
        <ButtonLink to="/invoices">View invoices</ButtonLink>
      </section>
      <RequestError {...failed} />
    </>
  );
}
