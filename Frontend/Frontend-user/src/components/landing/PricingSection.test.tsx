import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { provisionalLandingContent } from "../../content/landing";
import { PricingSection } from "./PricingSection";

function renderPricing(onBuy = vi.fn(), paymentsEnabled = true) {
  render(
    <PricingSection
      pricing={provisionalLandingContent.pricing}
      price={15000}
      brandMark="PB"
      productName="LE GUIDE PROVISOIRE"
      paymentsEnabled={paymentsEnabled}
      onBuy={onBuy}
    />,
  );
  return { onBuy };
}

describe("PricingSection", () => {
  it("déclenche l'achat au clic sur le bouton", () => {
    const { onBuy } = renderPricing();
    fireEvent.click(
      screen.getByRole("button", {
        name: new RegExp(provisionalLandingContent.pricing.ctaLabel),
      }),
    );
    expect(onBuy).toHaveBeenCalledTimes(1);
  });

  it("désactive l'achat quand les paiements sont coupés", () => {
    const { onBuy } = renderPricing(vi.fn(), false);
    const button = screen.getByRole("button", {
      name: new RegExp(provisionalLandingContent.pricing.ctaLabel),
    });
    expect(button).toBeDisabled();
    fireEvent.click(button);
    expect(onBuy).not.toHaveBeenCalled();
    expect(
      screen.getByText(provisionalLandingContent.pricing.paymentsDisabled),
    ).toBeInTheDocument();
  });
});
