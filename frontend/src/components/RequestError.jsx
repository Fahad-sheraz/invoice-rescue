import Alert from "./Alert.jsx";
import Button from "./Button.jsx";

// Shows a failed request. problem is an ApiError, or empty if everything is fine.
// "Try again" only helps if the server was the problem, not if the admin must correct something.
export default function RequestError({ problem, onRetry, canRetry = problem?.canTryAgain, small = false }) {
  if (!problem) return null;
  const message = (
    <Alert kind="error" small={small}>
      {problem.message}
    </Alert>
  );
  if (!canRetry) return message;
  return (
    <div className="flex flex-col items-start gap-lg">
      {message}
      <Button look="secondary" onClick={onRetry}>
        Try again
      </Button>
    </div>
  );
}
