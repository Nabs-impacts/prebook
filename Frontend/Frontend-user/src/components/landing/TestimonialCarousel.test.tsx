import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { provisionalLandingContent } from "../../content/landing";
import { TestimonialCarousel } from "./TestimonialCarousel";

const socialProof = provisionalLandingContent.socialProof;

function renderCarousel() {
  render(
    <TestimonialCarousel
      testimonials={socialProof.testimonials}
      previousLabel={socialProof.previousLabel}
      nextLabel={socialProof.nextLabel}
      slideLabelTemplate={socialProof.slideLabelTemplate}
      dotLabelTemplate={socialProof.dotLabelTemplate}
      regionLabel={socialProof.title}
    />,
  );
}

describe("TestimonialCarousel", () => {
  it("avance et recule dans les témoignages", async () => {
    const user = userEvent.setup();
    renderCarousel();

    const dots = screen.getAllByRole("button", { name: /Aller au témoignage/ });
    expect(dots[0]).toHaveAttribute("aria-current", "true");

    await user.click(
      screen.getByRole("button", { name: socialProof.nextLabel }),
    );
    expect(dots[1]).toHaveAttribute("aria-current", "true");

    await user.click(
      screen.getByRole("button", { name: socialProof.previousLabel }),
    );
    expect(dots[0]).toHaveAttribute("aria-current", "true");
  });

  it("désactive les flèches aux extrémités", async () => {
    const user = userEvent.setup();
    renderCarousel();

    const previous = screen.getByRole("button", {
      name: socialProof.previousLabel,
    });
    expect(previous).toBeDisabled();

    const next = screen.getByRole("button", { name: socialProof.nextLabel });
    for (let index = 1; index < socialProof.testimonials.length; index += 1) {
      await user.click(next);
    }
    expect(next).toBeDisabled();
  });

  it("affiche les témoignages texte sans mention d'aperçu provisoire", () => {
    renderCarousel();

    expect(screen.getByText("Mohamed Ali")).toBeInTheDocument();
    expect(screen.queryByText(/aperçu provisoire/i)).toBeNull();
  });
});
