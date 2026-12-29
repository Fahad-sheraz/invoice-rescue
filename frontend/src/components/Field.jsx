// A label, an input and its error message. All other props go to the input itself.
// The error is connected to the input, so a screen reader reads both together.
export default function Field({ id, label, error, as: Input = "input", ...inputProps }) {
  const errorId = `${id}-error`;
  return (
    <div className="flex flex-col gap-xs">
      <label htmlFor={id} className="text-label-md">
        {label}
      </label>
      <Input
        id={id}
        className="field w-full text-body-md disabled:opacity-50"
        aria-invalid={Boolean(error)}
        aria-describedby={error ? errorId : undefined}
        {...inputProps}
      />
      {error && (
        <p id={errorId} role="alert" className="text-body-sm text-on-rejected-container">
          {error}
        </p>
      )}
    </div>
  );
}
