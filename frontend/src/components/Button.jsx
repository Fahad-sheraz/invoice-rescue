import { Link } from "react-router";

const BASE =
  "inline-flex items-center justify-center gap-sm px-lg py-sm rounded text-label-lg " +
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary " +
  "transition-colors duration-100 ease-out disabled:opacity-50 disabled:cursor-not-allowed";

const LOOKS = {
  primary: "bg-primary text-on-primary enabled:hover:bg-on-primary-container",
  secondary:
    "bg-surface text-on-surface border border-outline-variant enabled:hover:bg-surface-container-low",
};

export default function Button({ look = "primary", className = "", ...props }) {
  return <button type="button" className={`${BASE} ${LOOKS[look]} ${className}`} {...props} />;
}

// Looks like a button, but opens another page.
export function ButtonLink({ look = "primary", ...props }) {
  const hover = look === "primary" ? "hover:bg-on-primary-container" : "hover:bg-surface-container-low";
  return <Link className={`${BASE} ${LOOKS[look]} ${hover}`} {...props} />;
}
