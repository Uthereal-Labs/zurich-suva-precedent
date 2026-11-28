// A text against an earlier text, word by word (`diffPieces` of src/lib/reading): added words on topaz, removed
// words struck through in grey.

import { Fragment } from "react";

interface Piece {
  part: { value: string; added?: boolean; removed?: boolean };
  at: number;
}

export function WordDiff({ pieces }: { pieces: Piece[] }) {
  return pieces.map(({ part, at }) =>
    part.added ? (
      <ins key={at} className="bg-topaz-soft no-underline">
        {part.value}
      </ins>
    ) : part.removed ? (
      <del key={at} className="text-faint">
        {part.value}
      </del>
    ) : (
      <Fragment key={at}>{part.value}</Fragment>
    ),
  );
}
