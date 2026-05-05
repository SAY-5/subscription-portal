import { describe, expect, it } from "vitest";
import { brandLabel, formatCents, formatDate, formatDow } from "@/lib/format";

describe("formatCents", () => {
  it("formats cents into USD by default", () => {
    expect(formatCents(1999)).toBe("$19.99");
  });

  it("rounds correctly", () => {
    expect(formatCents(0)).toBe("$0.00");
    expect(formatCents(100000)).toBe("$1,000.00");
  });
});

describe("formatDate", () => {
  it("formats valid ISO strings", () => {
    expect(formatDate("2026-01-15T00:00:00Z")).toMatch(/Jan/);
  });

  it("returns input for unparseable strings", () => {
    expect(formatDate("not-a-date")).toBe("not-a-date");
  });
});

describe("formatDow", () => {
  it("returns Monday for 0", () => {
    expect(formatDow(0)).toBe("Monday");
  });

  it("returns fallback for out of range", () => {
    expect(formatDow(99)).toBe("Day 99");
  });
});

describe("brandLabel", () => {
  it("maps known brands", () => {
    expect(brandLabel("visa")).toBe("Visa");
    expect(brandLabel("amex")).toBe("Amex");
  });

  it("returns input for unknown", () => {
    expect(brandLabel("custom")).toBe("custom");
  });
});
