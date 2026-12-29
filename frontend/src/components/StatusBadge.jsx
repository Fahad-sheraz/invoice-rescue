const LOOKS = {
  // What happened to a row
  Valid: "bg-valid-container text-on-valid-container",
  Duplicate: "bg-duplicate-container text-on-duplicate-container",
  Warning: "bg-warning-container text-on-warning-container",
  Conflict: "bg-conflict-container text-on-conflict-container",
  Rejected: "bg-rejected-container text-on-rejected-container",
  // The status of an invoice
  Paid: "bg-valid-container text-on-valid-container",
  Pending: "bg-warning-container text-on-warning-container",
  Refunded: "bg-rejected-container text-on-rejected-container",
  Cancelled: "bg-duplicate-container text-on-duplicate-container",
};

// The colour always comes with a word, so nobody has to know what a colour means.
export default function StatusBadge({ label, className = "text-label-md" }) {
  return (
    <span className={`inline-flex items-center rounded-sm px-sm py-xs ${LOOKS[label]} ${className}`}>
      {label}
    </span>
  );
}
