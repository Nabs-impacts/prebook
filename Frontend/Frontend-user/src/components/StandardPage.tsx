import type { ReactNode } from "react";
import { SimpleHeader } from "./SimpleHeader";

interface StandardPageProps {
  children: ReactNode;
}

export function StandardPage({ children }: StandardPageProps) {
  return (
    <>
      <SimpleHeader />
      <main className="main-content">
        <div className="container">{children}</div>
      </main>
    </>
  );
}
