import { useState } from "react";

import { postJson } from "../api.js";
import Alert from "../components/Alert.jsx";
import Button from "../components/Button.jsx";
import Field from "../components/Field.jsx";
import Icon from "../components/Icon.jsx";

export default function LoginPage({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSending, setIsSending] = useState(false);

  async function logIn(event) {
    event.preventDefault(); // the browser would load the page again
    setIsSending(true);
    setError("");
    try {
      const data = await postJson("login/", { username, password });
      onLogin(data.username);
    } catch (problem) {
      setError(problem.message);
      setIsSending(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-surface-container-low p-xl">
      <title>Log in — Invoice Rescue</title>
      <section
        aria-label="Log in"
        className="flex w-full max-w-[24rem] flex-col gap-xl rounded-md border border-outline-variant bg-surface p-2xl"
      >
        <header className="flex items-center gap-sm">
          <Icon name="receipt_long" className="text-headline-lg text-primary" />
          <h1 className="text-headline-md">Invoice Rescue</h1>
        </header>

        {error && (
          <Alert kind="error" small>
            {error}
          </Alert>
        )}

        <form className="flex flex-col gap-lg" onSubmit={logIn}>
          <Field
            id="username"
            label="Username"
            autoComplete="username"
            autoFocus
            required
            value={username}
            onChange={(event) => setUsername(event.target.value)}
          />
          <Field
            id="password"
            label="Password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          <Button type="submit" disabled={isSending} className="w-full">
            {isSending ? "Logging in…" : "Log in"}
          </Button>
        </form>
      </section>
    </main>
  );
}
