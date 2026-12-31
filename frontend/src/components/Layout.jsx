import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router";

import useLoad from "../hooks/useLoad.js";
import RequestError from "./RequestError.jsx";
import Sidebar from "./Sidebar.jsx";

// The sidebar with the current page next to it.
export default function Layout({ onLogout, logoutProblem }) {
  // The chosen file and its preview live here, because two pages need them: Import and Import Preview.
  // They are only in the memory of the browser. Nothing is saved until the admin confirms.
  const [upload, setUpload] = useState(null);

  // The small numbers in the sidebar. We ask for them again on every page.
  const { pathname } = useLocation();
  const { data: openWork, reload: reloadOpenWork } = useLoad("open-work/", pathname);

  useEffect(() => {
    window.scrollTo(0, 0); // a new page starts at the top
  }, [pathname]);

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar openWork={openWork} onLogout={onLogout} />
      <main className="flex min-w-0 flex-1 flex-col bg-surface">
        {logoutProblem && (
          <div className="px-2xl pt-xl">
            <RequestError problem={logoutProblem} onRetry={onLogout} />
          </div>
        )}
        <Outlet context={{ upload, setUpload, openWork, reloadOpenWork }} />
      </main>
    </div>
  );
}
