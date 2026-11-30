// Changes to a character stay behind the same presentation interface as playback.
export class Avatar {
  constructor(container, credit) {
    this.container = container;
    this.credit = credit;
    this.player = null;
    this.mode = "ready";
    this.headOnly = false;
    this.reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
    this.trackingPointer = false;
    this.container.addEventListener("pointerdown", () => {
      if (!this.player || this.reducedMotion.matches) return;
      this.trackingPointer = true;
      this.player.followPointer = "canvas";
      this.player.lookAt(null);
    });
    this.container.addEventListener("pointerleave", () => this.releasePointer());
    this.container.addEventListener("pointercancel", () => this.releasePointer());
    this.reducedMotion.addEventListener("change", () => {
      if (this.player) this.player.idle = !this.reducedMotion.matches;
      if (this.reducedMotion.matches) this.releasePointer();
    });
  }

  async load(source, attribution) {
    this.releasePointer();
    this.pending?.abort();
    const request = new AbortController();
    this.pending = request;
    try {
      const { Player } = await import("/avatar-player/index.js");
      if (request.signal.aborted) return null;
      if (!this.player) {
        const canvas = this.container.querySelector("canvas");
        this.player = new Player(canvas, {
          maxPixelRatio: 1,
          followPointer: false,
          idle: !this.reducedMotion.matches,
          lang: "es",
        });
        this.player.onContextLost = () => this.dispose();
      }
      const model = await this.player.load(source, {
        signal: AbortSignal.any([request.signal, AbortSignal.timeout(12000)]),
      });
      if (request.signal.aborted) return null;
      const author = model.meta?.author;
      this.credit.textContent = attribution || (typeof author === "string" && author
        ? "Personaje: " + author : "Personaje importado");
      this.container.hidden = false;
      this.frame(this.headOnly);
      this.state(this.mode);
      return model;
    } catch {
      if (!request.signal.aborted && !this.player?.model) this.dispose();
      return null;
    } finally {
      if (this.pending === request) this.pending = null;
    }
  }

  frame(headOnly) {
    this.headOnly = headOnly;
    if (this.player) this.player.view.head = headOnly;
  }

  level(value) {
    if (this.player) {
      const mouth = this.player.params.mouthOpen;
      const target = Math.min(1, Math.max(0, value));
      this.player.params.mouthOpen = mouth + (target - mouth) * (target > mouth ? .62 : .34);
    }
  }

  state(state) {
    const previous = this.mode;
    this.mode = state;
    if (!this.player) return;
    this.player.lookAt(state === "listening" && !this.trackingPointer ? 0 : null, 0);
    if (state !== "speaking") this.player.params.mouthOpen = 0;
    if (!this.reducedMotion.matches) {
      this.player.setExpression(state === "speaking" ? "smile" : null, .35);
      if (state === "speaking" && previous !== state) this.player.act("nod", .45);
    }
  }

  releasePointer() {
    this.trackingPointer = false;
    if (!this.player) return;
    this.player.followPointer = false;
    this.player.lookAt(this.mode === "listening" ? 0 : null, 0);
  }

  dispose() {
    this.releasePointer();
    this.pending?.abort();
    this.container.hidden = true;
    this.player?.dispose();
    this.player = null;
    const canvas = this.container.querySelector("canvas");
    canvas.replaceWith(canvas.cloneNode());
  }
}
