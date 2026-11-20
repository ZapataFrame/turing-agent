// The avatar receives presentation state and the level of the audio being played.
export class Avatar {
  constructor(container, credit) {
    this.container = container;
    this.credit = credit;
    this.player = null;
  }

  async load(attribution) {
    try {
      const { Player } = await import("/avatar-player/index.js");
      const canvas = this.container.querySelector("canvas");
      this.player = new Player(canvas, {
        maxPixelRatio: 1,
        followPointer: false,
        idle: !matchMedia("(prefers-reduced-motion: reduce)").matches,
        lang: "es",
      });
      this.player.onContextLost = () => this.dispose();
      await this.player.load("/avatar-model.livliv", { signal: AbortSignal.timeout(12000) });
      this.credit.textContent = attribution;
      this.container.hidden = false;
    } catch {
      this.dispose();
    }
  }

  level(value) {
    if (this.player) this.player.params.mouthOpen = Math.min(1, Math.max(0, value));
  }

  state(state) {
    if (!this.player) return;
    this.player.lookAt(state === "listening" ? 0 : null, 0);
    if (state !== "speaking") this.level(0);
  }

  dispose() {
    this.container.hidden = true;
    this.player?.dispose();
    this.player = null;
    const canvas = this.container.querySelector("canvas");
    canvas.replaceWith(canvas.cloneNode());
  }
}
