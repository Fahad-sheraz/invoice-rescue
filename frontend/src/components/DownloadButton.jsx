import { useState } from "react";

import { downloadFile } from "../api.js";
import Button from "./Button.jsx";

const LINK_LOOK = "text-label-md text-primary hover:underline disabled:opacity-50";

// Downloads a CSV file. asLink: looks like a link, for use inside a table.
export default function DownloadButton({ path, look, asLink = false, disabled = false, onError, children }) {
  const [isLoading, setIsLoading] = useState(false);

  async function download() {
    setIsLoading(true);
    onError("");
    try {
      await downloadFile(path);
    } catch (problem) {
      onError(problem.message);
    }
    setIsLoading(false);
  }

  const props = { onClick: download, disabled: disabled || isLoading, children };
  return asLink ? <button type="button" className={LINK_LOOK} {...props} /> : <Button look={look} {...props} />;
}
