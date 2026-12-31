import { useRef, useState } from "react";
import { useLocation, useNavigate, useOutletContext } from "react-router";

import { postJson } from "../utils/api.js";
import Alert from "../components/Alert.jsx";
import Button from "../components/Button.jsx";
import Icon from "../components/Icon.jsx";
import PageBody from "../components/PageBody.jsx";
import PageHeader from "../components/PageHeader.jsx";
import RequestError from "../components/RequestError.jsx";

const PREVIEW_FIRST = "You will see a preview first. Nothing is saved until you confirm.";

export default function ImportPage() {
  const { setUpload } = useOutletContext();
  const navigate = useNavigate();
  // ImportPreviewPage sends this note if it has no file to show, for example after a refresh.
  const isPreviewClosed = Boolean(useLocation().state?.isPreviewClosed);
  const fileInput = useRef(null);
  const [failed, setFailed] = useState(null); // the properties for <RequestError>
  const [isChecking, setIsChecking] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  async function checkFile(file) {
    if (!file || isChecking) return;
    setFailed(null);
    if (isPreviewClosed) navigate("/import", { replace: true, state: null }); // the note did its job
    setIsChecking(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const preview = await postJson("imports/preview/", form);
      setUpload({ file, preview, message: "" });
      navigate("/import/preview");
    } catch (problem) {
      setFailed({ problem, onRetry: () => checkFile(file) });
      setIsChecking(false);
    }
  }

  function chooseFile(event) {
    checkFile(event.target.files[0]);
    event.target.value = ""; // so the admin can correct the file and choose the same one again
  }

  function dropFile(event) {
    event.preventDefault(); // the browser would open the file
    setIsDragging(false);
    checkFile(event.dataTransfer.files[0]);
  }

  return (
    <PageBody width="max-w-4xl">
      <PageHeader title="Import invoices" text={PREVIEW_FIRST} />
      {isPreviewClosed && (
        <Alert>
          The preview is closed, because the browser does not keep your file. Please choose the CSV file again to see a
          new preview.
        </Alert>
      )}

      <section
        aria-label="Upload CSV file"
        onDragOver={(event) => {
          event.preventDefault(); // tells the browser that a file may be dropped here
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={dropFile}
        className={`flex min-h-80 flex-col items-center justify-center gap-lg rounded-md border-2 border-dashed p-2xl text-center ${
          isDragging ? "border-primary bg-primary-container" : "border-outline bg-surface-container-low"
        }`}
      >
        <Icon name="upload_file" className="text-headline-lg text-on-surface-variant" />
        <div className="flex max-w-[28rem] flex-col gap-xs">
          <p className="text-title-md">Drag and drop your invoice CSV file here</p>
          <p className="text-body-sm text-on-surface-variant">{PREVIEW_FIRST}</p>
        </div>
        <input
          ref={fileInput}
          type="file"
          accept=".csv"
          aria-label="CSV file"
          hidden
          onChange={chooseFile}
        />
        <Button disabled={isChecking} onClick={() => fileInput.current.click()}>
          {isChecking ? "Checking the file…" : "Choose CSV file"}
        </Button>
      </section>

      <RequestError {...failed} />
    </PageBody>
  );
}
