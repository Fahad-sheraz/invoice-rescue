import { NavLink } from "react-router";

import Icon from "./Icon.jsx";

const PAGES = [
  { to: "/dashboard", icon: "dashboard", label: "Dashboard" },
  { to: "/import", icon: "upload_file", label: "Import" },
  { to: "/conflicts", icon: "compare_arrows", label: "Conflicts", work: "conflicts" },
  { to: "/needs-review", icon: "rule", label: "Needs Review", work: "needs_review" },
  { to: "/invoices", icon: "description", label: "Invoices" },
  { to: "/history", icon: "history", label: "History" },
];

const ITEM = "flex w-full items-center gap-md rounded px-md py-sm text-label-lg";
const NORMAL =
  "text-on-surface-variant transition-colors duration-100 hover:bg-surface-container hover:text-on-surface";
const ACTIVE = "bg-primary-container text-on-primary-container";

// openWork: { conflicts, needs_review }, the small numbers next to two of the pages
export default function Sidebar({ openWork, onLogout }) {
  return (
    <aside className="flex min-h-screen w-sidebar-width shrink-0 flex-col justify-between border-r border-outline-variant bg-surface-container-low p-lg">
      <div className="flex flex-col gap-xl">
        <div className="flex items-center gap-sm px-sm py-xs">
          <Icon name="receipt_long" className="text-headline-md text-primary" />
          <span className="text-title-md">Invoice Rescue</span>
        </div>
        <nav aria-label="Main navigation" className="flex flex-col gap-xs">
          {PAGES.map((page) => (
            <SidebarItem key={page.to} page={page} count={openWork?.[page.work] ?? 0} />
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

function SidebarItem({ page, count }) {
  return (
    <NavLink to={page.to} className={({ isActive }) => `${ITEM} ${isActive ? ACTIVE : NORMAL}`}>
      <Icon name={page.icon} className="text-headline-md" />
      {page.label}
      {count > 0 && (
        <span className="ml-auto inline-flex items-center justify-center rounded-full bg-surface-container px-sm py-xs text-label-sm text-on-surface-variant tabular-nums">
          {count.toLocaleString("en-US")}
        </span>
      )}
    </NavLink>
  );
}
