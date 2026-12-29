// The white area next to the sidebar. Every page has its own maximum width in the design.
export default function PageBody({ width = "max-w-5xl", children }) {
  return <div className={`mx-auto flex w-full flex-col gap-xl px-2xl py-xl ${width}`}>{children}</div>;
}
