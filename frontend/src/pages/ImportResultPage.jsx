import { useState } from "react";
import { useOutletContext, useParams } from "react-router";

import Alert from "../components/Alert.jsx";
import { ButtonLink } from "../components/Button.jsx";
import CountCard, { CountCards } from "../components/CountCard.jsx";
import DownloadButton from "../components/DownloadButton.jsx";
import Icon from "../components/Icon.jsx";
import Loaded from "../components/Loaded.jsx";
import PageBody from "../components/PageBody.jsx";
import useLoad from "../useLoad.js";

export default function ImportResultPage() {
  const { importId } = useParams();
  const load = useLoad(`imports/${importId}/`);
  return (
    <PageBody width="max-w-4xl">
      <Loaded load={load}>{(result) => <Result result={result} />}</Loaded>
    </PageBody>
  );
}

function Result({ result }) {
  const { openWork } = useOutletContext();
  const [error, setError] = useState("");
  const counted = result.imported + result.skipped + result.conflicts + result.rejected;

  return (
    <>
      <header className="flex flex-col gap-xs">
        <title>Import complete — Invoice Rescue</title>
        <div className="flex items-center gap-sm">
          <Icon name="check_circle" className="text-headline-lg text-valid" />
          <h1 className="text-headline-lg">Import complete</h1>
        </div>
        <p className="text-body-md text-on-surface-variant tabular-nums">
          {counted} of {result.total_rows} rows accounted for.
        </p>
      </header>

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
          <DownloadButton look="secondary" path={`imports/${result.id}/errors/`} onError={setError}>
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
      {error && <Alert kind="error">{error}</Alert>}
    </>
  );
}
