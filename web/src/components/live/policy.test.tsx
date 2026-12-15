import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { LiveAgent } from "./LiveAgent";

const json = (body: unknown) => Promise.resolve({ ok: true, json: () => Promise.resolve(body) } as Response);

afterEach(() => vi.unstubAllGlobals());

describe("commit policy toggle", () => {
  it("offers four policies, sends strict, and says Strict runs live only when the service is down", async () => {
    const sent: string[] = [];
    vi.stubGlobal("fetch", vi.fn((url: string, init?: RequestInit) => {
      if (url.endsWith("/api/trace")) {
        sent.push(JSON.parse(String(init?.body)).policy);
        return Promise.reject(new Error("service asleep"));
      }
      return url.endsWith("/api/status")
        ? json({ voice: { gnani: false, elevenlabs: false }, provider_order: [] })
        : json([]);
    }));
    render(<LiveAgent />);
    const group = screen.getByRole("radiogroup", { name: "Commit policy" });
    expect(within(group).getAllByRole("radio")).toHaveLength(4);
    expect(screen.queryByText("Strict runs live only")).not.toBeInTheDocument();

    fireEvent.click(within(group).getByRole("radio", { name: "Strict (late corrections)" }));
    fireEvent.click(screen.getByRole("radio", { name: "Type a request" }));
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "black cap " } });

    await waitFor(() => expect(sent).toContain("strict"));
    expect(await screen.findByText("Strict runs live only")).toBeInTheDocument();
  });
});
