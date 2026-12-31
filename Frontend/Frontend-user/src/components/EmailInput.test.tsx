import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { EmailInput } from "./EmailInput";

function Harness() {
  const [value, setValue] = useState("");
  return (
    <label htmlFor="test-email">
      Email
      <EmailInput id="test-email" value={value} onValueChange={setValue} />
    </label>
  );
}

describe("EmailInput", () => {
  it("suggère une correction à la sortie du champ sans corriger automatiquement", async () => {
    const user = userEvent.setup();
    render(<Harness />);

    const input = screen.getByLabelText("Email");
    await user.type(input, "contact@gmial.com");
    await user.tab();

    const suggestion = screen.getByRole("button", {
      name: "Tu voulais dire contact@gmail.com ?",
    });
    expect(input).toHaveValue("contact@gmial.com");

    await user.click(suggestion);
    expect(input).toHaveValue("contact@gmail.com");
    expect(
      screen.queryByRole("button", { name: /Tu voulais dire/ }),
    ).not.toBeInTheDocument();
  });

  it("n'affiche aucune suggestion pour un domaine lointain", async () => {
    const user = userEvent.setup();
    render(<Harness />);

    const input = screen.getByLabelText("Email");
    await user.type(input, "contact@ecole.fr");
    await user.tab();

    expect(
      screen.queryByRole("button", { name: /Tu voulais dire/ }),
    ).not.toBeInTheDocument();
  });

  it("masque la suggestion dès que le champ est modifié", async () => {
    const user = userEvent.setup();
    render(<Harness />);

    const input = screen.getByLabelText("Email");
    await user.type(input, "contact@gmial.com");
    await user.tab();
    expect(
      screen.getByRole("button", { name: /Tu voulais dire/ }),
    ).toBeInTheDocument();

    await user.click(input);
    await user.type(input, "!");
    expect(
      screen.queryByRole("button", { name: /Tu voulais dire/ }),
    ).not.toBeInTheDocument();
  });
});
