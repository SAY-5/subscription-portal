import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StatusPill } from "@/components/StatusPill";

describe("StatusPill", () => {
  it("renders the status text with underscores replaced", () => {
    render(<StatusPill status="past_due" />);
    expect(screen.getByText("past due")).toBeInTheDocument();
  });

  it("falls back to default style for unknown status", () => {
    render(<StatusPill status="weird-status" />);
    expect(screen.getByText("weird-status")).toBeInTheDocument();
  });
});
