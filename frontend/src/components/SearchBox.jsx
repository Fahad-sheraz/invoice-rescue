import { useEffect, useRef, useState } from "react";

import Icon from "./Icon.jsx";

const WAIT = 300; // milliseconds

// A search field. It waits until the admin stops typing, so we do not search after every letter.
export default function SearchBox({ label, value, onSearch }) {
  const [text, setText] = useState(value);
  const lastSearch = useRef(value);

  useEffect(() => {
    if (text === lastSearch.current) return undefined;
    const timer = setTimeout(() => {
      lastSearch.current = text;
      onSearch(text);
    }, WAIT);
    return () => clearTimeout(timer);
  }, [text, onSearch]);

  useEffect(() => {
    // The search was changed somewhere else, for example with the Clear or the Back button.
    if (value !== lastSearch.current) {
      lastSearch.current = value;
      setText(value);
    }
  }, [value]);

  return (
    <div className="relative min-w-64 flex-1">
      <Icon
        name="search"
        className="absolute top-1/2 left-md -translate-y-1/2 text-headline-md text-on-surface-variant"
      />
      <input
        type="search"
        aria-label={label}
        placeholder={label}
        value={text}
        onChange={(event) => setText(event.target.value)}
        className="field w-full pl-2xl text-body-md"
      />
    </div>
  );
}
