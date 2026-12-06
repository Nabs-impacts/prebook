import type { ReactNode } from "react";

interface HighlightProps {
  children: ReactNode;
}

export function Highlight({ children }: HighlightProps) {
  return <span className="hl">{children}</span>;
}
