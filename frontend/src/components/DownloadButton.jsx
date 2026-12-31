import { useEffect, useState } from "react";

import { downloadFile } from "../utils/api.js";
import Button from "./Button.jsx";

const LINK_LOOK = "text-label-md text-primary hover:underline disabled:opacity-50";

// Downloads a CSV file. asLink: looks like a link, for use inside a table.
// onError gets the properties for <RequestError>, or null if there is no error.
export default function DownloadButton({ path, look, asLink = false, disabled = false, onError, children }) {
  const [isLoading, setIsLoading] = useState(false);

  // With another filter the old error must go away. Its "Try again" would download the old list.
  useEffect(() => {
    onError(null);
  }, [path, onError]);

  async function download() {
    setIsLoading(true);
    onError(null);
    try {
      await downloadFile(path);
    } catch (problem) {
      onError({ problem, onRetry: download });
    }
    setIsLoading(false);
  }

  const props = { onClick: download, disabled: disabled || isLoading, children };
  return asLink ? <button type="button" className={LINK_LOOK} {...props} /> : <Button look={look} {...props} />;
}
