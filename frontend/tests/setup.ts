import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// jsdom lacks these.
const dom = typeof window !== "undefined";
if (dom) Object.assign(HTMLDialogElement.prototype, {
  showModal(this: HTMLDialogElement) { this.open = true; },
  close(this: HTMLDialogElement) { this.open = false; },
});
if (dom) {
  window.scrollTo = () => {};
  Element.prototype.scrollIntoView = () => {};
}

afterEach(() => {
  if (!dom) return;
  cleanup();
  localStorage.clear();
  window.history.replaceState(null, "", "/");
});
