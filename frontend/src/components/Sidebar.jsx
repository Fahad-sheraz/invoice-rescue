import { NavLink } from "react-router";

import Icon from "./Icon.jsx";

// The pages with "ready: false" are built in Checkpoint 2.
const PAGES = [
  { to: "/dashboard", icon: "dashboard", label: "Dashboard", ready: false },
  { to: "/import", icon: "upload_file", label: "Import", ready: true },
  { to: "/conflicts", icon: "compare_arrows", label: "Conflicts", ready: false },
  { to: "/needs-review", icon: "rule", label: "Needs Review", ready: false },
  { to: "/invoices", icon: "description", label: "Invoices", ready: false },
  { to: "/history", icon: "history", label: "History", ready: false },
];

const ITEM = "flex w-full items-center gap-md rounded px-md py-sm text-label-lg";
const NORMAL =
  "text-on-surface-variant transition-colors duration-100 hover:bg-surface-container hover:text-on-surface";
const ACTIVE = "bg-primary-container text-on-primary-container";
const DISABLED = "text-on-surface-variant opacity-50 cursor-not-allowed";

export default function Sidebar({ onLogout }) {
  return (
    <aside className="flex min-h-screen w-sidebar-width shrink-0 flex-col justify-between border-r border-outline-variant bg-surface-container-low p-lg">
      <div className="flex flex-col gap-xl">
        <div className="flex items-center gap-sm px-sm py-xs">
          <Icon name="receipt_long" className="text-headline-md text-primary" />
          <span className="text-title-md">Invoice Rescue</span>
        </div>
        <nav aria-label="Main navigation" className="flex flex-col gap-xs">
          {PAGES.map((page) => (
            <SidebarItem key={page.to} page={page} />
          ))}
        </nav>
      </div>

      <div className="border-t border-outline-variant pt-lg">
        <button type="button" onClick={onLogout} className={`${ITEM} ${NORMAL}`}>
          <Icon name="logout" className="text-headline-md" />
          Log out
        </button>
      </div>
    </aside>
  );
}

function SidebarItem({ page }) {
  const content = (
    <>
      <Icon name={page.icon} className="text-headline-md" />
      {page.label}
    </>
  );
  if (!page.ready) {
    return (
      <span aria-disabled="true" className={`${ITEM} ${DISABLED}`}>
        {content}
      </span>
    );
  }
  return (
    <NavLink to={page.to} className={({ isActive }) => `${ITEM} ${isActive ? ACTIVE : NORMAL}`}>
      {content}
    </NavLink>
  );
}
