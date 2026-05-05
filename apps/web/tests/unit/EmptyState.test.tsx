import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EmptyState } from "@/components/EmptyState";
import { ErrorState } from "@/components/ErrorState";

describe("EmptyState", () => {
  it("renders the title and body", () => {
    render(<EmptyState title="Nothing here" body="Add some." />);
    expect(screen.getByText("Nothing here")).toBeInTheDocument();
    expect(screen.getByText("Add some.")).toBeInTheDocument();
  });
});

describe("ErrorState", () => {
  it("uses the default title", () => {
    render(<ErrorState />);
    expect(screen.getByRole("alert")).toHaveTextContent("Something went wrong");
  });

  it("renders the message when provided", () => {
    render(<ErrorState message="boom" />);
    expect(screen.getByRole("alert")).toHaveTextContent("boom");
  });
});
