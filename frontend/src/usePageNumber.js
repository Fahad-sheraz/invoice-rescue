import { useSearchParams } from "react-router";

// The page number of a long list lives in the web address (?page=2).
// So a refresh and the Back button show the same rows again.
export default function usePageNumber() {
  const [params, setParams] = useSearchParams();

  function setPage(number) {
    setParams((current) => {
      const next = new URLSearchParams(current);
      next.set("page", number);
      return next;
    });
  }

  return [Number(params.get("page")) || 1, setPage];
}
