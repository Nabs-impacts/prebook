import type { ReactNode } from "react";
import { provisionalLandingContent } from "../content/landing";
import { LandingFooter } from "./landing/LandingFooter";
import { SimpleHeader } from "./SimpleHeader";

interface StandardPageProps {
  children: ReactNode;
}

export function StandardPage({ children }: StandardPageProps) {
  const { footer, creator } = provisionalLandingContent;

  return (
    <>
      <SimpleHeader />
      <main className="main-content">
        <div className="container">{children}</div>
      </main>
      <div className="container">
        <LandingFooter footer={footer} creatorName={creator.name} />
      </div>
    </>
  );
}
