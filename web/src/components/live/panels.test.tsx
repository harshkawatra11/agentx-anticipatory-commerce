import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import correction from "@/test/fixtures/trace-correction.json";
import late from "@/test/fixtures/trace-late.json";
import type { Trace } from "@/lib/types";
import { CommitCard } from "./CommitCard";
import { EventLog } from "./EventLog";
import { FilterPanel } from "./FilterPanel";
import { WordTape } from "./WordTape";

const tc = correction as unknown as Trace;
const tl = late as unknown as Trace;
const n = tc.steps.length;

describe("WordTape", () => {
  it("shows only the words heard so far", () => {
    render(<WordTape trace={tc} upto={3} />);
    expect(screen.getByText("maroon")).toBeInTheDocument();
    expect(screen.queryByText("Tanaro")).not.toBeInTheDocument();
    expect(screen.getByText(/word 3 of 14/)).toBeInTheDocument();
  });
  it("marks the commit word and how early it was", () => {
    render(<WordTape trace={tc} upto={n} />);
    expect(screen.getByText("committed")).toBeInTheDocument();
    expect(screen.getByText(/committed at word 9, 5 words before the end/)).toBeInTheDocument();
  });
  it("shows a prompt when empty and the partial voice words", () => {
    render(<WordTape trace={null} upto={0} partial={["kaala"]} />);
    expect(screen.getByText("kaala")).toBeInTheDocument();
  });
});

describe("FilterPanel", () => {
  it("shows the corrected size with the old value struck through", () => {
    render(<FilterPanel trace={tc} upto={n} />);
    expect(screen.getByText("XS")).toBeInTheDocument();
    expect(screen.getByText("M")).toHaveClass("line-through");
    expect(screen.getByText("corrected")).toBeInTheDocument();
    expect(screen.getByText("kurtas")).toBeInTheDocument();
  });
  it("labels a late constraint at the end of the request", () => {
    render(<FilterPanel trace={tl} upto={tl.steps.length} />);
    expect(screen.getByText("late")).toBeInTheDocument();
  });
  it("shows any for unsaid slots at the start", () => {
    render(<FilterPanel trace={tc} upto={1} />);
    expect(screen.getAllByText("any")).toHaveLength(5);
  });
});

describe("CommitCard", () => {
  it("waits before the commit", () => {
    render(<CommitCard trace={tc} upto={5} finished={false} />);
    expect(screen.getByText(/Waiting/)).toBeInTheDocument();
  });
  it("shows the product, the word and the verified final check", () => {
    render(<CommitCard trace={tc} upto={n} finished />);
    expect(screen.getByText(/Shown to the shopper at word 9 of 14/)).toBeInTheDocument();
    expect(screen.getByText(tc.committed!.product.title)).toBeInTheDocument();
    expect(screen.getByText(/commit verified, no extra search/)).toBeInTheDocument();
    expect(screen.getByRole("meter")).toHaveAttribute("aria-valuenow", "100");
  });
});

describe("EventLog", () => {
  it("lists the correction and the commit", () => {
    render(<EventLog trace={tc} upto={n} />);
    expect(screen.getByText(/Size changed M to XS/)).toBeInTheDocument();
    expect(screen.getByText(/Committed P0553 after one counted search/)).toBeInTheDocument();
  });
});
