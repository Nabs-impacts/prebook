import { Fragment } from "react";
import type { TextRun } from "../../content/landing";

interface RichTextProps {
  runs: TextRun[];
}

export function RichText({ runs }: RichTextProps) {
  return (
    <>
      {runs.map((run, index) => (
        <Fragment key={`${run.text}-${index}`}>
          {run.emphasis ? <strong className="rich-strong">{run.text}</strong> : run.text}
        </Fragment>
      ))}
    </>
  );
}
