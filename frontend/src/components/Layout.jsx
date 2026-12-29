import { useState } from "react";
import { Outlet } from "react-router";

import Sidebar from "./Sidebar.jsx";

// The sidebar with the current page next to it.
export default function Layout({ onLogout }) {
  // The chosen file and its preview live here, because two pages need them: Import and Import Preview.
  // They are only in the memory of the browser. Nothing is saved until the admin confirms.
  const [upload, setUpload] = useState(null);

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar onLogout={onLogout} />
      <main className="flex min-w-0 flex-1 flex-col bg-surface">
        <Outlet context={{ upload, setUpload }} />
      </main>
    </div>
  );
}
