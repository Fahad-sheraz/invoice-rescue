import useIsSlow from "../hooks/useIsSlow.js";
import RequestError from "./RequestError.jsx";

// Shows grey boxes or an error, and the page content as soon as the data is there.
// load comes from useLoad(). placeholder: the grey boxes. children is a function: (data) => what to show
export default function Loaded({ load, placeholder, children }) {
  const isSlow = useIsSlow(load.isLoading);

  // While we load again, the old content stays for a short moment. After 300 ms the grey boxes replace it.
  if (load.isLoading && (isSlow || !load.data)) {
    return (
      // The label is only read aloud by a screen reader.
      <div role="status" aria-label="Loading">
        {isSlow && placeholder}
      </div>
    );
  }
  if (load.problem) return <RequestError problem={load.problem} onRetry={load.reload} canRetry />;
  return children(load.data);
}
