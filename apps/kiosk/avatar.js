// Changes to a character stay behind the same presentation interface as playback.
export class Avatar {
  constructor(container, credit) {
    this.container = container;
    this.credit = credit;
    this.player = null;
    this.mode = "ready";
    this.reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
    this.resizeObserver = new ResizeObserver(() => this.frame());
    this.resizeObserver.observe(this.container);
    this.container.addEventListener("pointerdown", () => {
      if (!this.player || this.reducedMotion.matches) return;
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
      this.credit.textContent = attribution;
      this.container.hidden = false;
      this.frame();
      this.state(this.mode);
      return model;
    } catch {
      if (!request.signal.aborted && !this.player?.model) this.dispose();
      return null;
    } finally {
      if (this.pending === request) this.pending = null;
    }
  }

  frame() {
    if (!this.player) return;
    this.player.view.head = false;
    const size = this.player.model?.size;
    const { width, height } = this.container.getBoundingClientRect();
    if (!size || !width || !height) {
      this.player.view.zoom = 1;
      this.player.view.y = 0;
      return;
    }
    // LivLiv centers the drawing by default. Align its lower edge with the
    // stage instead, including after a resize or a change of character.
    const scale = Math.min(width / size[0], height / size[1]);
    this.player.view.zoom = 1.04;
    this.player.view.y = (size[1] * scale * 1.04 / height - 1) / 2 - .015;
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
    this.player.lookAt(null);
    if (state !== "speaking") this.player.params.mouthOpen = 0;
    if (!this.reducedMotion.matches) {
      this.player.setExpression(state === "speaking" ? "smile" : null, .35);
      if (state === "speaking" && previous !== state) this.player.act("nod", .45);
    }
  }

  releasePointer() {
    if (!this.player) return;
    this.player.followPointer = false;
    this.player.lookAt(null);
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
