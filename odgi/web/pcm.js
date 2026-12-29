// Bound worklet messages to 250 ms. A flush acknowledges the final partial buffer.
class PCM extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Int16Array(4000);
    this.used = 0;
    this.port.onmessage = () => {
      this.flush();
      this.done = true;
      this.port.postMessage(null);
    };
  }
  flush() {
    if (this.used) this.port.postMessage(this.buffer.slice(0, this.used));
    this.used = 0;
  }
  process(inputs) {
    if (this.done) return false;
    for (const x of inputs[0][0] || []) {
      this.buffer[this.used++] = Math.round(Math.min(1, Math.max(-1, x)) * 32767);
      if (this.used === this.buffer.length) this.flush();
    }
    return true;
  }
}
registerProcessor("pcm", PCM);
