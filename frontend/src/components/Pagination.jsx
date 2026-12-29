import Button from "./Button.jsx";

// Django sends 50 rows at a time. With one page there is nothing to choose.
export default function Pagination({ page, pages, onChange }) {
  if (pages <= 1) return null;
  return (
    <nav aria-label="Pages" className="flex flex-wrap items-center justify-center gap-sm">
      <Button look="secondary" disabled={page === 1} onClick={() => onChange(page - 1)}>
        Previous
      </Button>
      {pageNumbers(page, pages).map((number, position) =>
        number === null ? (
          <span key={`gap-${position}`} className="text-on-surface-variant">
            …
          </span>
        ) : (
          <Button
            key={number}
            look={number === page ? "primary" : "secondary"}
            aria-label={`Page ${number}`}
            aria-current={number === page ? "page" : undefined}
            onClick={() => onChange(number)}
          >
            {number}
          </Button>
        ),
      )}
      <Button look="secondary" disabled={page === pages} onClick={() => onChange(page + 1)}>
        Next
      </Button>
    </nav>
  );
}

// The first page, the last page and the pages around the current one. null is a gap: 1 … 6 7 8 … 20
function pageNumbers(page, pages) {
  const numbers = [];
  for (let number = 1; number <= pages; number += 1) {
    const isNear = Math.abs(number - page) <= 1;
    if (number === 1 || number === pages || isNear) numbers.push(number);
    else if (numbers.at(-1) !== null) numbers.push(null);
  }
  return numbers;
}
