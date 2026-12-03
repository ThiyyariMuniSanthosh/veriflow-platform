import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import axe from "axe-core";
import { AuthProvider } from "../context/AuthContext";
import { LandingPage } from "../pages/LandingPage";
import { AuthPage } from "../pages/AuthPage";

describe("VERIFLOW Frontend & Accessibility Smoke Tests", () => {
  it("renders the LandingPage with VERIFLOW tagline and zero axe-core critical violations", async () => {
    const { container } = render(
      <AuthProvider>
        <MemoryRouter>
          <LandingPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(screen.getByText(/Don't Just Build Software\. Prove It Works\./i)).toBeTruthy();
    expect(screen.getByRole("heading", { name: /Six Real Verification Engines/i })).toBeTruthy();

    const results = await axe.run(container, {
      rules: { "color-contrast": { enabled: false } }, // jsdom lacks computed CSS layout
    });
    expect(results.violations).toEqual([]);
  });

  it("renders AuthPage form fields with accessible labels", async () => {
    const { container } = render(
      <AuthProvider>
        <MemoryRouter>
          <AuthPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(screen.getByLabelText(/Work email/i)).toBeTruthy();
    expect(screen.getByLabelText(/Password/i)).toBeTruthy();

    const results = await axe.run(container, {
      rules: { "color-contrast": { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });
});
