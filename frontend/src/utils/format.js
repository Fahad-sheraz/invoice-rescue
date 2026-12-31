// Turns values from the API into text for the screen.

// "1250.50" becomes "Rs 1,250.50". The amount stays text, so no digit can get lost.
export function formatMoney(amount) {
  const isNegative = amount.startsWith("-");
  const digits = isNegative ? amount.slice(1) : amount;
  const [whole, decimals] = digits.split(".");
  const withCommas = whole.replace(/\B(?=(\d{3})+$)/g, ",");
  return `${isNegative ? "-" : ""}Rs ${withCommas}.${decimals}`;
}

// "2026-12-31" becomes "31/12/2026"
export function formatDate(day) {
  return day.split("-").reverse().join("/");
}

// plural(1, "row") is "1 row" and plural(5, "row") is "5 rows"
export function plural(count, word) {
  return `${count.toLocaleString("en-US")} ${word}${count === 1 ? "" : "s"}`;
}
