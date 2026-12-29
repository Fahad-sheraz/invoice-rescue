// Every request to Django goes through this file.

export const LOGGED_OUT = "logged-out";

function readCookie(name) {
  const cookie = document.cookie.split("; ").find((text) => text.startsWith(`${name}=`));
  return cookie ? cookie.slice(name.length + 1) : "";
}

// An error with a message that we can show to the admin.
export class ApiError extends Error {
  constructor(status, data) {
    super(data.error || data.detail || "Something went wrong. Please try again.");
    this.status = status;
    this.data = data;
  }
}

async function send(path, options = {}) {
  let response;
  try {
    response = await fetch(`/api/${path}`, options);
  } catch {
    throw new ApiError(0, { error: "Cannot reach the server. Please try again." });
  }
  if (response.ok) return response;

  if (response.status === 401) {
    // The login is over. App.jsx hears this and shows the login page.
    window.dispatchEvent(new Event(LOGGED_OUT));
  }
  // A crashed server may answer with something that is not JSON.
  const data = await response.json().catch(() => ({}));
  throw new ApiError(response.status, data);
}

export async function getJson(path) {
  const response = await send(path);
  return response.json();
}

// data is a normal object, or a FormData object if we send a file.
export async function postJson(path, data = {}) {
  const isForm = data instanceof FormData;
  const headers = { "X-CSRFToken": readCookie("csrftoken") };
  if (!isForm) headers["Content-Type"] = "application/json";

  const body = isForm ? data : JSON.stringify(data);
  const response = await send(path, { method: "POST", headers, body });
  return response.json();
}

// Save a CSV download. We use fetch and not a plain link, so an error can be shown on the page.
export async function downloadFile(path) {
  const response = await send(path);
  const fileName = /filename="(.+)"/.exec(response.headers.get("Content-Disposition"))[1];
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await response.blob());
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(link.href);
}
