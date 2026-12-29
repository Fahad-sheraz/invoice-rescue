import Icon from "./Icon.jsx";

const LOOKS = {
  info: { icon: "info", box: "bg-surface-container-low text-on-surface", iconColor: "text-on-surface-variant" },
  error: { icon: "error", box: "bg-rejected-container text-on-rejected-container", iconColor: "" },
  success: { icon: "check_circle", box: "bg-valid-container text-on-valid-container", iconColor: "" },
};

export default function Alert({ kind = "info", small = false, children }) {
  const look = LOOKS[kind];
  const size = small ? "gap-sm px-md py-sm text-body-sm" : "gap-md px-lg py-md text-body-md";
  return (
    // "alert" is read aloud at once. That is right for errors, but too loud for other messages.
    <div
      role={kind === "error" ? "alert" : "status"}
      className={`flex items-center rounded-md border border-outline-variant ${size} ${look.box}`}
    >
      <Icon name={look.icon} className={`shrink-0 text-headline-md ${look.iconColor}`} />
      <span>{children}</span>
    </div>
  );
}
