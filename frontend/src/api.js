// Every request to Django goes through this file.

export const LOGGED_OUT = "logged-out";

const MAX_WAIT = 10_000; // milliseconds
const NO_ANSWER = "Cannot reach the server. Please try again.";
const TOO_SLOW = "The server did not answer within 10 seconds. Please try again.";

function readCookie(name) {
  const cookie = document.cookie.split("; ").find((text) => text.startsWith(`${name}=`));
  return cookie ? cookie.slice(name.length + 1) : "";
}

// An error with a message that we can show to the admin. Status 0 means: we got no useful answer.
export class ApiError extends Error {
  constructor(status, data) {
    super(data.error || data.detail || "Something went wrong. Please try again.");
    this.status = status;
    this.data = data;
    // The server is away, slow or crashed. The same request can work a moment later.
    this.canTryAgain = status === 0 || status >= 500;
  }
}

// readAnswer: what to do with a good answer. It is inside the time limit too.
async function send(path, readAnswer, options = {}) {
  const stopper = new AbortController();
  const timer = setTimeout(() => stopper.abort(), MAX_WAIT);
  try {
    const response = await fetch(`/api/${path}`, {
      ...options,
      // Without this header ngrok can answer with its own warning page instead of our data.
      headers: { ...options.headers, "ngrok-skip-browser-warning": "1" },
      signal: stopper.signal,
    });
    if (response.ok) return await readAnswer(response);

    if (response.status === 401) {
      // The login is over. App.jsx hears this and shows the login page.
      window.dispatchEvent(new Event(LOGGED_OUT));
    }
    // A crashed server may answer with something that is not JSON.
    throw new ApiError(response.status, await response.json().catch(() => ({})));
  } catch (problem) {
    if (problem instanceof ApiError) throw problem;
    throw new ApiError(0, { error: stopper.signal.aborted ? TOO_SLOW : NO_ANSWER });
  } finally {
    clearTimeout(timer);
  }
}

export function getJson(path) {
  return send(path, (response) => response.json());
}

// data is a normal object, or a FormData object if we send a file.
export async function postJson(path, data = {}) {
  // Django gives the browser its CSRF cookie with this answer. Without the cookie it refuses every POST.
  if (!readCookie("csrftoken")) await getJson("login/");

  const isForm = data instanceof FormData;
  const headers = { "X-CSRFToken": readCookie("csrftoken") };
  if (!isForm) headers["Content-Type"] = "application/json";

  const body = isForm ? data : JSON.stringify(data);
  return send(path, (response) => response.json(), { method: "POST", headers, body });
}

// Save a CSV download. We use fetch and not a plain link, so an error can be shown on the page.
export function downloadFile(path) {
  return send(path, async (response) => {
    const fileName = /filename="(.+)"/.exec(response.headers.get("Content-Disposition"))[1];
    const link = document.createElement("a");
    link.href = URL.createObjectURL(await response.blob());
    link.download = fileName;
    link.click();
    URL.revokeObjectURL(link.href);
  });
}
