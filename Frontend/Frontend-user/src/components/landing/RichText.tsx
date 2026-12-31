import { Fragment } from "react";
import { Scale } from "lucide-react";
import type { TextRun } from "../../content/landing";

const RUN_ICONS = {
  scale: Scale,
} as const;

interface RichTextProps {
  runs: TextRun[];
}

export function RichText({ runs }: RichTextProps) {
  return (
    <>
      {runs.map((run, index) => {
        const Icon = run.icon ? RUN_ICONS[run.icon] : null;
        const content = run.emphasis ? (
          <strong className="rich-strong">{run.text}</strong>
        ) : (
          run.text
        );
        return (
          <Fragment key={`${run.text}-${index}`}>
            {Icon ? (
              <Icon size={16} aria-hidden="true" className="rich-icon" />
            ) : null}
            {content}
          </Fragment>
        );
      })}
    </>
  );
}
