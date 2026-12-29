import { useCallback, useEffect, useState } from "react";

import { getJson } from "./api.js";

// Loads data from the API when a page opens, and again when the address changes or after reload().
// refreshKey is optional: when this value changes, the data is loaded again too.
export default function useLoad(path, refreshKey) {
  const [result, setResult] = useState({ data: null, error: "", isLoading: true });
  const [round, setRound] = useState(0);

  useEffect(() => {
    // If the address changes quickly, an old answer can arrive last. Then we must ignore it.
    let isOutdated = false;
    setResult((current) => ({ ...current, isLoading: true }));
    getJson(path)
      .then((data) => {
        if (!isOutdated) setResult({ data, error: "", isLoading: false });
      })
      .catch((problem) => {
        if (!isOutdated) setResult({ data: null, error: problem.message, isLoading: false });
      });
    return () => {
      isOutdated = true;
    };
  }, [path, round, refreshKey]);

  const reload = useCallback(() => setRound((number) => number + 1), []);
  return { ...result, reload };
}
