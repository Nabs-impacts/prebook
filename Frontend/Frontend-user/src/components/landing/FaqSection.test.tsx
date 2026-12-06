import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { provisionalLandingContent } from "../../content/landing";
import { FaqSection } from "./FaqSection";

const faq = provisionalLandingContent.faq;

describe("FaqSection", () => {
  it("ouvre et referme une question", async () => {
    const user = userEvent.setup();
    render(<FaqSection faq={faq} />);

    const first = faq.items[0];
    expect(first).toBeDefined();
    if (!first) {
      return;
    }

    const button = screen.getByRole("button", { name: first.question });
    expect(button).toHaveAttribute("aria-expanded", "false");

    await user.click(button);
    expect(button).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText(first.answer)).toBeInTheDocument();

    await user.click(button);
    expect(button).toHaveAttribute("aria-expanded", "false");
  });

  it("relie chaque bouton à son panneau", () => {
    render(<FaqSection faq={faq} />);
    faq.items.forEach((item, index) => {
      const button = screen.getByRole("button", { name: item.question });
      expect(button).toHaveAttribute("aria-controls", `faq-panel-${index}`);
    });
  });
});
