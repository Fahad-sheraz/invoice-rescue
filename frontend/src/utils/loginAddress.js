// The way to the login page and back.

const FIRST_PAGE = "/dashboard";

// /invoices?status=paid becomes /login?next=%2Finvoices%3Fstatus%3Dpaid
export function loginAddress({ pathname, search }) {
  if (pathname === "/") return "/login";
  return `/login?next=${encodeURIComponent(pathname + search)}`;
}

// search is the part of the login address after the "?".
// Anyone can send the admin a link with a bad "next". So we only accept a page of this app.
export function pageAfterLogin(search) {
  const next = new URLSearchParams(search).get("next") ?? "";
  if (!next.startsWith("/")) return FIRST_PAGE;

  let address;
  try {
    // We let the browser read the address, because it knows all tricks: "/\evil.com" also means another website.
    address = new URL(next, window.location.origin);
  } catch {
    return FIRST_PAGE;
  }
  const page = address.pathname + address.search;
  // An address that starts with "//" is another website too.
  const isInThisApp = address.origin === window.location.origin && !page.startsWith("//");
  return isInThisApp ? page : FIRST_PAGE;
}
