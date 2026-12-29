// The white area next to the sidebar. Every page has its own maximum width in the design.
export default function PageBody({ width = "max-w-5xl", gap = "gap-xl", children }) {
  return <div className={`mx-auto flex w-full flex-col px-2xl py-xl ${width} ${gap}`}>{children}</div>;
}
