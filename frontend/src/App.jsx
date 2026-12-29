import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router";

import { LOGGED_OUT, getJson, postJson } from "./api.js";
import Alert from "./components/Alert.jsx";
import Layout from "./components/Layout.jsx";
import ImportPage from "./pages/ImportPage.jsx";
import ImportPreviewPage from "./pages/ImportPreviewPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";

export default function App() {
  const [username, setUsername] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getJson("login/")
      .then((data) => setUsername(data.username))
      .catch((problem) => setError(problem.message))
      .finally(() => setIsLoading(false));
  }, []);

  useEffect(() => {
    // api.js sends this message when Django says that the login is over.
    const showLogin = () => setUsername(null);
    window.addEventListener(LOGGED_OUT, showLogin);
    return () => window.removeEventListener(LOGGED_OUT, showLogin);
  }, []);

  async function logOut() {
    try {
      await postJson("logout/");
      setUsername(null);
    } catch (problem) {
      setError(problem.message);
    }
  }

  if (isLoading) return <p className="p-xl text-body-md text-on-surface-variant">Loading…</p>;
  if (error) {
    return (
      <div className="p-xl">
        <Alert kind="error">{error} Then refresh this page.</Alert>
      </div>
    );
  }
  if (!username) return <LoginPage onLogin={setUsername} />;

  return (
    <Routes>
      <Route element={<Layout onLogout={logOut} />}>
        <Route path="/import" element={<ImportPage />} />
        <Route path="/import/preview" element={<ImportPreviewPage />} />
        <Route path="*" element={<Navigate to="/import" replace />} />
      </Route>
    </Routes>
  );
}
