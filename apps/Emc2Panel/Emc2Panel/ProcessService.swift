import AVFoundation
import Combine
import Foundation

final class ProcessService: ObservableObject {
    enum Role: String {
        case listen, audio
    }

    @Published private(set) var listenRunning = false
    @Published private(set) var audioRunning = false
    @Published var lastLog: String = ""

    private var listenProc: Process?
    private var audioProc: Process?
    private var pollTimer: Timer?

    func syncWithSystem() {
        listenRunning = pgrep(matching: "emc2 listen")
        audioRunning = pgrep(matching: "emc2 audio")
    }

    func startListen(dmxDevice: String) {
        killAllMatching("emc2 listen")
        listenProc = launch(
            ["-m", "emc2", "listen", "--device", dmxDevice],
            role: .listen
        )
        syncWithSystem()
    }

    func stopListen() {
        terminate(listenProc)
        listenProc = nil
        killAllMatching("emc2 listen")
        syncWithSystem()
        lastLog = "listen stopped"
    }

    func startAudio(device: String, gain: Double, noFlash: Bool) {
        AVCaptureDevice.requestAccess(for: .audio) { [weak self] granted in
            DispatchQueue.main.async {
                guard let self else { return }
                if !granted {
                    self.lastLog =
                        "Microphone denied — System Settings → Privacy → Microphone → Emc2Panel + Python"
                    return
                }
                self.killAllMatching("emc2 audio")
                var args = ["-m", "emc2", "audio", "--device", device, "--gain", String(format: "%.2f", gain)]
                if noFlash { args.append("--no-flash") }
                self.audioProc = self.launch(args, role: .audio)
                self.syncWithSystem()
            }
        }
    }

    func stopAudio() {
        terminate(audioProc)
        audioProc = nil
        killAllMatching("emc2 audio")
        syncWithSystem()
        lastLog = "audio stopped"
    }

    func startPolling() {
        pollTimer?.invalidate()
        pollTimer = Timer.scheduledTimer(withTimeInterval: 1.0, repeats: true) { [weak self] _ in
            self?.syncWithSystem()
        }
    }

    func stopPolling() {
        pollTimer?.invalidate()
        pollTimer = nil
    }

    func forceLightsOff(dmxDevice: String) {
        stopAudio()
        stopListen()
        killAllMatching("emc2 listen")
        killAllMatching("emc2 audio")
        OSCControl.sendFloat(address: "/audio/rms", port: OSCControl.busPort, value: 0)

        let python = Emc2Paths.python
        let proc = Process()
        proc.executableURL = python
        proc.arguments = ["-m", "emc2", "blackout", "--device", dmxDevice]
        proc.currentDirectoryURL = Emc2Paths.repoRoot
        proc.standardOutput = Pipe()
        proc.standardError = Pipe()
        try? proc.run()
        proc.waitUntilExit()

        syncWithSystem()
        listenProc = nil
        audioProc = nil
        lastLog = "Blackout — listen/audio stopped, DMX zeroed"
    }

    private func pgrep(matching pattern: String) -> Bool {
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: "/usr/bin/pgrep")
        proc.arguments = ["-f", pattern]
        let pipe = Pipe()
        proc.standardOutput = pipe
        proc.standardError = Pipe()
        try? proc.run()
        proc.waitUntilExit()
        return proc.terminationStatus == 0
    }

    private func killAllMatching(_ pattern: String) {
        let kill = Process()
        kill.executableURL = URL(fileURLWithPath: "/usr/bin/pkill")
        kill.arguments = ["-f", pattern]
        try? kill.run()
        kill.waitUntilExit()
        usleep(250_000)
    }

    private func launch(_ args: [String], role: Role) -> Process? {
        let python = Emc2Paths.python
        let root = Emc2Paths.repoRoot
        guard FileManager.default.isExecutableFile(atPath: python.path) else {
            lastLog = "Missing \(python.path) — pip install -e . in emc2"
            return nil
        }

        let proc = Process()
        let pipe = Pipe()
        proc.executableURL = python
        proc.arguments = args
        proc.currentDirectoryURL = root
        var env = ProcessInfo.processInfo.environment
        env["PYTHONUNBUFFERED"] = "1"
        proc.environment = env
        proc.standardOutput = pipe
        proc.standardError = pipe
        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty, let chunk = String(data: data, encoding: .utf8) else { return }
            let line = chunk.split(separator: "\n").last.map(String.init) ?? chunk
            DispatchQueue.main.async {
                self?.lastLog = line.trimmingCharacters(in: .whitespacesAndNewlines)
            }
        }
        proc.terminationHandler = { [weak self] p in
            pipe.fileHandleForReading.readabilityHandler = nil
            DispatchQueue.main.async {
                self?.syncWithSystem()
                if p.terminationStatus != 0 && !(self?.lastLog.contains("exited") ?? false) {
                    self?.lastLog = "\(role.rawValue) exited \(p.terminationStatus)"
                }
            }
        }
        do {
            try proc.run()
            lastLog = "Running: python \(args.joined(separator: " "))"
            return proc
        } catch {
            lastLog = "Launch failed: \(error.localizedDescription)"
            return nil
        }
    }

    private func terminate(_ proc: Process?) {
        guard let proc, proc.isRunning else { return }
        proc.terminate()
    }
}

final class BoothModel: ObservableObject {
    @Published var gain: Double = 0.85 {
        didSet {
            if processService.audioRunning {
                OSCControl.sendGain(gain)
            }
        }
    }

    @Published var dmxDevice = Emc2Paths.defaultDmxDevice
    @Published var audioDevice = Emc2Paths.defaultAudioDevice
    @Published var showAudioPanel = false

    let processService = ProcessService()
    private var bag = Set<AnyCancellable>()

    init() {
        processService.objectWillChange
            .receive(on: DispatchQueue.main)
            .sink { [weak self] _ in self?.objectWillChange.send() }
            .store(in: &bag)
        processService.startPolling()
        processService.syncWithSystem()
    }

    var listenRunning: Bool { processService.listenRunning }
    var audioRunning: Bool { processService.audioRunning }
    var lastLog: String { processService.lastLog }

    func toggleListen() {
        if processService.listenRunning {
            processService.stopListen()
        } else {
            processService.startListen(dmxDevice: dmxDevice)
        }
    }

    func toggleAudio() {
        if processService.audioRunning {
            processService.stopAudio()
            showAudioPanel = false
        } else {
            processService.startAudio(device: audioDevice, gain: gain, noFlash: true)
            showAudioPanel = true
            OSCControl.sendGain(gain)
        }
    }

    @Published private(set) var pingInProgress = false

    func shutdownAll() {
        processService.forceLightsOff(dmxDevice: dmxDevice)
        showAudioPanel = false
    }

    func forceLightsOff() {
        processService.forceLightsOff(dmxDevice: dmxDevice)
        showAudioPanel = false
    }

    func runOscPingTest() {
        guard processService.listenRunning else {
            processService.lastLog = "Start DMX listen first, then Test flash"
            objectWillChange.send()
            return
        }
        guard !pingInProgress else { return }
        pingInProgress = true
        Task {
            await OSCControl.pingBurst(rms: 0.8, count: 20, intervalMs: 150)
            await MainActor.run {
                pingInProgress = false
                processService.lastLog = "OSC ping: 20× /audio/rms 0.8 → :9200"
                objectWillChange.send()
            }
        }
    }
}