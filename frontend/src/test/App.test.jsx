import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import App from "../App";

vi.mock("../api/services", () => ({
  taxonomyApi: {
    industries: vi.fn().mockResolvedValue({ data: [{ id: "1", name: "Software Development" }, { id: "2", name: "Healthcare" }] }),
  },
  profileApi: { get: vi.fn().mockRejectedValue(new Error("unauthenticated")) },
  subscriptionApi: { plans: vi.fn().mockResolvedValue({ data: [] }) },
  authApi: { login: vi.fn(), register: vi.fn(), logout: vi.fn() },
  notificationApi: { list: vi.fn().mockResolvedValue({ data: [] }) },
}));

describe("AI Interview Preparation Platform UI", () => {
  it("renders landing page with dynamic industries and navigation", async () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <App />
      </MemoryRouter>
    );
    expect(screen.getByRole("heading", { name: /Smarter Interview Preparation Across 25\+ Global Industries/i })).toBeInTheDocument();
    expect(await screen.findByText("Software Development")).toBeInTheDocument();
    expect(await screen.findByText("Healthcare")).toBeInTheDocument();
  });

  it("redirects unauthenticated dashboard access to login", async () => {
    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <App />
      </MemoryRouter>
    );
    expect(await screen.findByRole("heading", { name: /Welcome Back/i })).toBeInTheDocument();
  });
});
