import { useCallback, useEffect, useState } from "react";

import { getJson } from "../utils/api.js";

// Loads data from the API when a page opens, and again when the address changes or after reload().
// refreshKey is optional: when this value changes, the data is loaded again too.
export default function useLoad(path, refreshKey) {
  const [result, setResult] = useState({ data: null, problem: null, isLoading: true });
  const [round, setRound] = useState(0);

  useEffect(() => {
    // If the address changes quickly, an old answer can arrive last. Then we must ignore it.
    let isOutdated = false;
    setResult((current) => ({ ...current, problem: null, isLoading: true }));
    getJson(path)
      .then((data) => {
        if (!isOutdated) setResult({ data, problem: null, isLoading: false });
      })
      .catch((problem) => {
        if (!isOutdated) setResult({ data: null, problem, isLoading: false });
      });
    return () => {
      isOutdated = true;
    };
  }, [path, round, refreshKey]);

  const reload = useCallback(() => setRound((number) => number + 1), []);
  return { ...result, reload };
}
