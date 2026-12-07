import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ReportDownloads } from "../components/ReportDownloads";
import { fetchReportDownload } from "../services/reports";

vi.mock("../services/reports", () => ({ fetchReportDownload: vi.fn() }));
const createUrl = vi.fn(() => "blob:report-download");
const revokeUrl = vi.fn();
let filename = "";

beforeEach(() => {
  vi.resetAllMocks();
  vi.useFakeTimers();
  filename = "";
  createUrl.mockReturnValue("blob:report-download");
  const OriginalURL = URL;
  vi.stubGlobal(
    "URL",
    class extends OriginalURL {
      static createObjectURL = createUrl;
      static revokeObjectURL = revokeUrl;
    },
  );
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    filename = this.download;
  });
});
afterEach(() => {
  vi.runOnlyPendingTimers();
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it("downloads the selected format with a safe report filename and releases the blob", async () => {
  vi.mocked(fetchReportDownload).mockResolvedValue(
    new Blob(["%PDF-example"], { type: "application/pdf" }),
  );
  render(<ReportDownloads reportId="saved-report" />);
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Download PDF" }));
  });
  expect(fetchReportDownload).toHaveBeenCalledWith("saved-report", "pdf");
  expect(filename).toBe("medassist-saved-report.pdf");
  expect(createUrl).toHaveBeenCalledTimes(1);
  vi.advanceTimersByTime(1000);
  expect(revokeUrl).toHaveBeenCalledWith("blob:report-download");
});

it("shows download errors and lets the patient choose another format", async () => {
  vi.mocked(fetchReportDownload)
    .mockRejectedValueOnce(
      new Error("Download HTML or JSON to preserve all text."),
    )
    .mockResolvedValueOnce(new Blob(["report"]));
  render(<ReportDownloads reportId="saved-report" />);
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Download PDF" }));
  });
  expect(screen.getByRole("alert")).toHaveTextContent("Download HTML or JSON");
  expect(createUrl).not.toHaveBeenCalled();
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Download HTML" }));
  });
  expect(fetchReportDownload).toHaveBeenLastCalledWith("saved-report", "html");
  expect(filename).toBe("medassist-saved-report.html");
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("ignores a pending download when the report changes", async () => {
  let complete!: (blob: Blob) => void;
  vi.mocked(fetchReportDownload).mockReturnValue(
    new Promise((resolve) => {
      complete = resolve;
    }),
  );
  const view = render(<ReportDownloads reportId="first-report" />);
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Download PDF" }));
  });
  expect(screen.getByRole("status")).toHaveTextContent("Preparing");
  view.rerender(<ReportDownloads reportId="second-report" />);
  await act(async () => {
    complete(new Blob(["old report"]));
  });
  expect(createUrl).not.toHaveBeenCalled();
  expect(filename).toBe("");
});
