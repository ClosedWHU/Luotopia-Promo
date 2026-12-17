import AVFoundation
import Foundation

struct Note: Decodable {
    let start: Double
    let end: Double
    let pitch: UInt8
    let velocity: UInt8
}

struct Part: Decodable {
    let program: UInt8
    let pan: Float
    let volume: Float
    let notes: [Note]
}

struct Score: Decodable {
    let rate: Double
    let frames: Int
    let parts: [Part]
}

struct NoteEvent {
    let frame: Int
    let instrument: Int
    let pitch: UInt8
    let velocity: UInt8
}

let scoreURL = URL(fileURLWithPath: CommandLine.arguments[1])
let outputURL = URL(fileURLWithPath: CommandLine.arguments[2])
let score = try JSONDecoder().decode(Score.self, from: Data(contentsOf: scoreURL))
let soundBank = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
let format = AVAudioFormat(standardFormatWithSampleRate: score.rate, channels: 2)!
let capacity: AVAudioFrameCount = 4096
let engine = AVAudioEngine()

let instruments = try score.parts.map { part in
    let instrument = AVAudioUnitSampler()
    engine.attach(instrument)
    engine.connect(instrument, to: engine.mainMixerNode, format: format)
    try instrument.loadSoundBankInstrument(
        at: soundBank, program: part.program,
        bankMSB: UInt8(kAUSampler_DefaultMelodicBankMSB), bankLSB: UInt8(kAUSampler_DefaultBankLSB)
    )
    instrument.pan = part.pan
    instrument.volume = part.volume
    return instrument
}

let events = score.parts.enumerated().flatMap { instrument, part in
    part.notes.flatMap { note in
        [NoteEvent(frame: Int((note.start * score.rate).rounded()), instrument: instrument,
                   pitch: note.pitch, velocity: note.velocity),
         NoteEvent(frame: Int((note.end * score.rate).rounded()), instrument: instrument,
                   pitch: note.pitch, velocity: 0)]
    }
}.sorted { ($0.frame, $0.velocity) < ($1.frame, $1.velocity) }

try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: capacity)
try engine.start()
let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: capacity)!
var samples: [Float] = []
samples.reserveCapacity(score.frames * 2)
var frame = 0
var eventIndex = 0
while frame < score.frames {
    while eventIndex < events.count && events[eventIndex].frame == frame {
        let event = events[eventIndex]
        let instrument = instruments[event.instrument]
        if event.velocity > 0 {
            instrument.startNote(event.pitch, withVelocity: event.velocity, onChannel: 0)
        } else {
            instrument.stopNote(event.pitch, onChannel: 0)
        }
        eventIndex += 1
    }

    let nextEvent = eventIndex < events.count ? events[eventIndex].frame : score.frames
    let frameCount = min(nextEvent - frame, score.frames - frame, Int(capacity))
    let status = try engine.renderOffline(AVAudioFrameCount(frameCount), to: buffer)
    guard status == .success, buffer.frameLength == frameCount, let channels = buffer.floatChannelData else {
        throw NSError(domain: "LuotopiaEnsemble", code: Int(status.rawValue))
    }
    for index in 0..<frameCount {
        samples.append(channels[0][index])
        samples.append(channels[1][index])
    }
    frame += frameCount
}

try samples.withUnsafeBytes { try Data($0).write(to: outputURL) }
