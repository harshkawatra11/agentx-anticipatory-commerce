import { describe, expect, it } from "vitest";
import correction from "@/test/fixtures/trace-correction.json";
import late from "@/test/fixtures/trace-late.json";
import { buildEvents } from "@/components/live/EventLog";
import { candidateSeries, earlyShare, formatValue, lateSlots, rupees, slotState, wordRoles } from "./trace";
import type { Trace } from "./types";
import { WordStabilizer } from "./voice";

const tc = correction as unknown as Trace;
const tl = late as unknown as Trace;

describe("slotState", () => {
  it("is unknown before anything is said", () => {
    expect(slotState(undefined, "colour")).toBe("unknown");
    expect(slotState(tc.steps[0], "colour")).toBe("unknown");
  });
  it("is settled once a value is read", () => {
    expect(slotState(tc.steps[2], "colour")).toBe("settled");
  });
  it("is corrected after a marked correction", () => {
    expect(slotState(tc.steps[6], "size")).toBe("corrected");
  });
});

describe("wordRoles", () => {
  it("colours each word by the slot it filled and marks the correction word", () => {
    const step = tc.steps[tc.steps.length - 1];
    const roles = wordRoles(step, tc.words.length);
    expect(roles[2]).toBe("colour");
    expect(roles[5]).toBe("marker");
    expect(roles[6]).toBe("size");
    expect(roles[7]).toBe("brand");
    expect(roles[8]).toBe("category");
  });
  it("returns nulls with no step", () => {
    expect(wordRoles(undefined, 3)).toEqual([null, null, null]);
  });
});

describe("trace helpers", () => {
  it("finds constraints named after the product was pinned", () => {
    expect([...lateSlots(tl)]).toContain("colour");
  });
  it("candidate series never drops below one", () => {
    const s = candidateSeries(tc);
    expect(s).toHaveLength(tc.steps.length);
    expect(Math.min(...s.map((x) => x.count))).toBeGreaterThanOrEqual(1);
    expect(s.find((x) => x.committed)?.t).toBe(tc.committed?.at);
  });
  it("earliness matches the committed word", () => {
    expect(earlyShare(tc)).toBeCloseTo(5 / 14, 5);
  });
  it("formats budgets in rupees with Indian grouping", () => {
    expect(formatValue("max_price", 150000)).toBe("under ₹1,50,000");
    expect(formatValue("colour", "navy")).toBe("navy");
    expect(formatValue("size", null)).toBe("");
    expect(rupees(4999)).toBe("₹4,999");
  });
});

describe("event log", () => {
  it("narrates the correction, the zone and the commit in order", () => {
    const evs = buildEvents(tc, tc.steps.length);
    const kinds = evs.map((e) => e.kind);
    expect(kinds).toContain("correction");
    expect(kinds).toContain("commit");
    expect(kinds.indexOf("correction")).toBeLessThan(kinds.indexOf("commit"));
    expect(evs.find((e) => e.kind === "correction")?.text).toMatch(/M to XS/);
  });
  it("shows nothing before the first word", () => {
    expect(buildEvents(tc, 0)).toEqual([]);
  });
});

describe("WordStabilizer (browser speech)", () => {
  it("holds the last interim word back", () => {
    const s = new WordStabilizer();
    expect(s.update("", "black").stable).toEqual([]);
    expect(s.update("", "black Pacevo").stable).toEqual(["black"]);
    const r = s.update("", "black Pacevo run");
    expect(r.stable).toEqual(["black", "Pacevo"]);
    expect(r.partial).toEqual(["run"]);
  });
  it("releases everything on a final result", () => {
    const s = new WordStabilizer();
    s.update("", "black Pace");
    expect(s.update("black Pacevo shoes", "").stable).toEqual(["black", "Pacevo", "shoes"]);
  });
  it("never takes back a released word because of a shorter interim", () => {
    const s = new WordStabilizer();
    s.update("", "black Pacevo");
    s.update("", "black Pacevo running");
    expect(s.update("", "black").stable).toEqual(["black", "Pacevo"]);
  });
});
