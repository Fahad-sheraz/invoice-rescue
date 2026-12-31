import { formatMoney } from "../utils/format.js";

// Money that went out has a minus and is red.
export default function Money({ amount }) {
  return (
    <span className={amount.startsWith("-") ? "text-on-rejected-container" : ""}>{formatMoney(amount)}</span>
  );
}
