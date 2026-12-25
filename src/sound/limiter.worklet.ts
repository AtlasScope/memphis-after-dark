/** Runs the limiter on the audio thread. */
import { Limiter } from './limiter'

// The worklet's own globals, which the standard library typings leave out.
declare const sampleRate: number
declare class AudioWorkletProcessor {
  readonly port: MessagePort
}
declare function registerProcessor(name: string, make: new () => AudioWorkletProcessor): void

class LimiterProcessor extends AudioWorkletProcessor {
  private readonly limiter = new Limiter(sampleRate)

  process(inputs: Float32Array[][], outputs: Float32Array[][]): boolean {
    const input = inputs[0]!
    this.limiter.process(input.length === 1 ? [input[0]!, input[0]!] : input, outputs[0]!)
    return true
  }
}

registerProcessor('limiter', LimiterProcessor)
