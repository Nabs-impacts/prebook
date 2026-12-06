import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { provisionalLandingContent } from "../../content/landing";
import { SocialProofSection } from "./SocialProofSection";

const socialProof = provisionalLandingContent.socialProof;

describe("SocialProofSection", () => {
  it("affiche le nombre d'achats quand le réglage est actif", () => {
    const { container } = render(
      <SocialProofSection
        socialProof={socialProof}
        purchasesCount={1234}
        showPurchasesCount
      />,
    );

    const number = container.querySelector(".social-count-number");
    expect(number).not.toBeNull();
    expect(number?.textContent?.replace(/\s/g, "")).toBe("1234");
    expect(screen.getByText(socialProof.countCaption)).toBeInTheDocument();
  });

  it("masque le nombre et sa légende quand le réglage est désactivé", () => {
    const { container } = render(
      <SocialProofSection
        socialProof={socialProof}
        purchasesCount={1234}
        showPurchasesCount={false}
      />,
    );

    expect(container.querySelector(".social-count-number")).toBeNull();
    expect(screen.queryByText(socialProof.countCaption)).toBeNull();
  });

  it("masque le nombre quand la valeur est absente", () => {
    const { container } = render(
      <SocialProofSection
        socialProof={socialProof}
        purchasesCount={null}
        showPurchasesCount
      />,
    );

    expect(container.querySelector(".social-count-number")).toBeNull();
  });
});
