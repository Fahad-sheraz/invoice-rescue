import { startTransition, useCallback, useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router";

import { LOGGED_OUT, postJson } from "./utils/api.js";
import Layout from "./components/Layout.jsx";
import { loginAddress, pageAfterLogin } from "./utils/loginAddress.js";
import ConflictsPage from "./pages/ConflictsPage.jsx";
import DashboardPage, { StartPage } from "./pages/DashboardPage.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";
import ImportPage from "./pages/ImportPage.jsx";
import ImportPreviewPage from "./pages/ImportPreviewPage.jsx";
import ImportResultPage from "./pages/ImportResultPage.jsx";
import InvoicesPage from "./pages/InvoicesPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import NeedsReviewPage from "./pages/NeedsReviewPage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
import useLoad from "./hooks/useLoad.js";

// The browser remembers only "I was logged in", no name and no secret. So after a refresh the right
// page is there at once, and we do not wait for Django. Django still checks the login for all data.
const WAS_LOGGED_IN = "was-logged-in";

export default function App() {
  // "yes", "no", or "probably": it was "yes" last time, and Django has not answered yet.
  const [login, setLogin] = useState(localStorage.getItem(WAS_LOGGED_IN) ? "probably" : "no");
  const [logoutProblem, setLogoutProblem] = useState(null);
  const check = useLoad("login/");
  const location = useLocation();
  const navigate = useNavigate();

  const changeLogin = useCallback((isLoggedIn) => {
    if (isLoggedIn) localStorage.setItem(WAS_LOGGED_IN, "yes");
    else localStorage.removeItem(WAS_LOGGED_IN);
    setLogin(isLoggedIn ? "yes" : "no");
  }, []);

  useEffect(() => {
    if (check.data) changeLogin(Boolean(check.data.username));
  }, [check.data, changeLogin]);

  useEffect(() => {
    // api.js sends this message when Django says that the login is over.
    const loginIsOver = () => changeLogin(false);
    window.addEventListener(LOGGED_OUT, loginIsOver);
    return () => window.removeEventListener(LOGGED_OUT, loginIsOver);
  }, [changeLogin]);

  function afterLogin() {
    changeLogin(true);
    check.reload(); // an older answer, from before the login, is now ignored
  }

  async function logOut() {
    setLogoutProblem(null);
    try {
      await postJson("logout/");
    } catch (problem) {
      // 401 means that the login was already over. That is what we want.
      if (problem.status !== 401) {
        setLogoutProblem(problem);
        return;
      }
    }
    // Both changes must happen together. Otherwise the page that we leave asks for a login first.
    startTransition(() => {
      changeLogin(false);
      navigate("/login");
    });
  }

  const layout = <Layout onLogout={logOut} logoutProblem={logoutProblem} />;
  return (
    <Routes>
      <Route
        path="/login"
        element={
          login === "yes" ? (
            <Navigate to={pageAfterLogin(location.search)} replace />
          ) : (
            <LoginPage onLogin={afterLogin} />
          )
        }
      />
      {/* Every other page needs a login. */}
      <Route element={login === "no" ? <Navigate to={loginAddress(location)} replace /> : layout}>
        <Route path="/" element={login === "yes" ? <Navigate to="/dashboard" replace /> : <StartPage check={check} />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/import" element={<ImportPage />} />
        <Route path="/import/preview" element={<ImportPreviewPage />} />
        <Route path="/import/result/:importId" element={<ImportResultPage />} />
        <Route path="/conflicts" element={<ConflictsPage />} />
        <Route path="/needs-review" element={<NeedsReviewPage />} />
        <Route path="/invoices" element={<InvoicesPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
