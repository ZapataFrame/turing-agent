// AudioWorklet runs in its own thread and sends bounded chunks for local WAV conversion.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.batch = new Float32Array(2048);
    this.offset = 0;
    this.stopped = false;
    this.port.onmessage = () => {
      if (this.stopped) return;
      this.stopped = true;
      this.flush();
      this.port.postMessage("done");
    };
  }

  flush() {
    if (!this.offset) return;
    const samples = this.batch.slice(0, this.offset);
    this.port.postMessage(samples, [samples.buffer]);
    this.offset = 0;
  }

  process(inputs) {
    if (this.stopped) return false;
    for (const sample of inputs[0]?.[0] ?? []) {
      this.batch[this.offset++] = sample;
      if (this.offset === this.batch.length) this.flush();
    }
    return true;
  }
}
registerProcessor("capture", Capture);
