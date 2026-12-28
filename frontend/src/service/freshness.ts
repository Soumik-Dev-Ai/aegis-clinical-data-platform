/**
 * Sequence-bound requests. Identity is the sequence number, never the input value, so the
 * first Q in Q → V → Q can never replace the latest Q.
 */
export class Latest {
  private sequence = 0;
  private controller: AbortController | null = null;

  next() {
    this.cancel();
    const sequence = this.sequence;
    const controller = new AbortController();
    this.controller = controller;
    return { signal: controller.signal, isCurrent: () => sequence === this.sequence };
  }

  /** Invalidates whatever is in flight, whether or not the transport honours abort. */
  cancel() {
    this.sequence += 1;
    this.controller?.abort();
    this.controller = null;
  }
}
