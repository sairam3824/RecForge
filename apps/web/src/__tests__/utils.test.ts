import { describe, expect, it } from "vitest";

import { scoreToPercent, titleCase } from "@/lib/utils";

describe("utils", () => {
  it("formats recommendation scores", () => {
    expect(scoreToPercent(0.834)).toBe("83% match");
  });

  it("turns snake case into title case", () => {
    expect(titleCase("top_picks")).toBe("Top Picks");
  });
});

