import Alert from "./Alert.jsx";
import Button from "./Button.jsx";

// Shows "Loading" or an error, and the page content as soon as the data is there.
// load comes from useLoad(). children is a function: (data) => what to show
export default function Loaded({ load, children }) {
  if (load.error) {
    return (
      <div className="flex flex-col items-start gap-lg">
        <Alert kind="error">{load.error}</Alert>
        <Button look="secondary" onClick={load.reload}>
          Try again
        </Button>
      </div>
    );
  }
  if (!load.data) {
    return (
      <p role="status" className="text-body-md text-on-surface-variant">
        Loading…
      </p>
    );
  }
  return children(load.data);
}
