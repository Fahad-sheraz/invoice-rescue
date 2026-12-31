import { useEffect, useState } from "react";

const SHORT_WAIT = 300; // milliseconds

// True if the loading takes longer than 300 ms. Placeholders for a shorter time would only flicker.
export default function useIsSlow(isLoading) {
  const [isSlow, setIsSlow] = useState(false);

  useEffect(() => {
    if (!isLoading) return undefined;
    const timer = setTimeout(() => setIsSlow(true), SHORT_WAIT);
    return () => {
      clearTimeout(timer);
      setIsSlow(false);
    };
  }, [isLoading]);

  return isSlow;
}
