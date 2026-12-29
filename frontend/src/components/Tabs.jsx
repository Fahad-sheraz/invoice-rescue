const TAB =
  "border-b-2 pb-md text-label-lg tabular-nums focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary";

// tabs: [{ value, label }]
export default function Tabs({ label, tabs, current, onChange }) {
  return (
    <div role="tablist" aria-label={label} className="flex items-center gap-lg border-b border-outline-variant">
      {tabs.map((tab) => (
        <button
          key={tab.value}
          type="button"
          role="tab"
          aria-selected={tab.value === current}
          onClick={() => onChange(tab.value)}
          className={`${TAB} ${
            tab.value === current
              ? "border-primary text-on-surface"
              : "border-transparent text-on-surface-variant hover:text-on-surface"
          }`}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}
