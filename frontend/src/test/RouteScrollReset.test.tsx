import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Link, MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { RouteScrollReset } from "../components/RouteScrollReset";

it("starts the next page at the top after navigating from a scrolled page", async () => {
  const scroll = vi.spyOn(window, "scrollTo").mockImplementation(() => {});
  render(<MemoryRouter initialEntries={["/symptoms"]}>
    <RouteScrollReset /><Link to="/reports">Open reports</Link>
  </MemoryRouter>);
  scroll.mockClear();
  await userEvent.click(screen.getByRole("link", { name: "Open reports" }));
  expect(scroll).toHaveBeenCalledWith(0, 0);
  scroll.mockRestore();
});
