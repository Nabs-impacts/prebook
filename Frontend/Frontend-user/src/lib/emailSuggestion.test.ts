import { describe, expect, it } from "vitest";
import { suggestEmailCorrection } from "./emailSuggestion";

describe("suggestEmailCorrection", () => {
  it("corrige les fautes de frappe courantes", () => {
    expect(suggestEmailCorrection("jean.gmial.com")).toBeNull();
    expect(suggestEmailCorrection("contact@gmial.com")).toBe(
      "contact@gmail.com",
    );
    expect(suggestEmailCorrection("contact@gmai.com")).toBe(
      "contact@gmail.com",
    );
    expect(suggestEmailCorrection("contact@gmail.co")).toBe(
      "contact@gmail.com",
    );
    expect(suggestEmailCorrection("contact@gmail.con")).toBe(
      "contact@gmail.com",
    );
    expect(suggestEmailCorrection("contact@yaho.fr")).toBe(
      "contact@yahoo.fr",
    );
    expect(suggestEmailCorrection("contact@hotmial.com")).toBe(
      "contact@hotmail.com",
    );
    expect(suggestEmailCorrection("contact@outlok.com")).toBe(
      "contact@outlook.com",
    );
    expect(suggestEmailCorrection("contact@oragne.fr")).toBe(
      "contact@orange.fr",
    );
  });

  it("ne propose rien pour un domaine déjà valide", () => {
    expect(suggestEmailCorrection("contact@gmail.com")).toBeNull();
    expect(suggestEmailCorrection("contact@yahoo.fr")).toBeNull();
    expect(suggestEmailCorrection("contact@proton.me")).toBeNull();
    expect(suggestEmailCorrection("CONTACT@GMAIL.COM")).toBeNull();
  });

  it("ne propose rien pour un domaine éloigné ou exotique", () => {
    expect(suggestEmailCorrection("contact@ecole.fr")).toBeNull();
    expect(suggestEmailCorrection("contact@entreprise.com")).toBeNull();
    expect(suggestEmailCorrection("contact@gmail.com.evil.net")).toBeNull();
    expect(suggestEmailCorrection("contact@mail.gmail.com")).toBeNull();
  });

  it("ignore les entrées invalides", () => {
    expect(suggestEmailCorrection("")).toBeNull();
    expect(suggestEmailCorrection("pas-un-email")).toBeNull();
    expect(suggestEmailCorrection("@gmail.com")).toBeNull();
    expect(suggestEmailCorrection("contact@")).toBeNull();
    expect(suggestEmailCorrection("contact@gmail")).toBeNull();
  });

  it("conserve la partie locale telle quelle", () => {
    expect(suggestEmailCorrection("  Jean.Dupont+tag@gmial.com  ")).toBe(
      "Jean.Dupont+tag@gmail.com",
    );
  });
});
