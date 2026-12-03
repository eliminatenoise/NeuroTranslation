class LocalVoicePcm extends AudioWorkletProcessor {
  constructor() { super(); this.pending = new Float32Array(2048); this.length = 0; }
  process(inputs) {
    const channel=inputs[0]?.[0];if (!channel) return true;
    for (let offset=0;offset<channel.length;) {
      const count=Math.min(this.pending.length-this.length,channel.length-offset);
      this.pending.set(channel.subarray(offset,offset+count),this.length);
      this.length+=count;offset+=count;
      if (this.length===this.pending.length) {
        this.port.postMessage(this.pending,[this.pending.buffer]);
        this.pending=new Float32Array(2048);this.length=0;
      }
    }
    return true;
  }
}
registerProcessor('local-voice-pcm',LocalVoicePcm);
