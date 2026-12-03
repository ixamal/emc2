import SwiftUI

struct ContentView: View {
    @EnvironmentObject private var booth: BoothModel

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("emc²")
                .font(.largeTitle.weight(.semibold))

            Text("Show Mac · loopback OSC → USB DMX")
                .font(.subheadline)
                .foregroundStyle(.secondary)

            HStack(spacing: 12) {
                serviceButton(
                    title: "DMX listen",
                    subtitle: "127.0.0.1:9200",
                    running: booth.listenRunning,
                    action: booth.toggleListen
                )
                serviceButton(
                    title: "Audio follow",
                    subtitle: booth.audioDevice,
                    running: booth.audioRunning,
                    action: booth.toggleAudio
                )
            }

            HStack(spacing: 10) {
                Button {
                    booth.runOscPingTest()
                } label: {
                    HStack {
                        Image(systemName: "bolt.fill")
                        Text(booth.pingInProgress ? "Flashing…" : "Test flash")
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                }
                .buttonStyle(.borderedProminent)
                .disabled(!booth.listenRunning || booth.pingInProgress)
                .help("Same as emc2 ping — needs DMX listen")

                Button(role: .destructive) {
                    booth.forceLightsOff()
                } label: {
                    HStack {
                        Image(systemName: "lightbulb.slash")
                        Text("Blackout")
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                }
                .buttonStyle(.bordered)
                .help("Stop listen/audio and send DMX all-off")
            }

            if booth.showAudioPanel || booth.audioRunning {
                GroupBox {
                    VStack(alignment: .leading, spacing: 10) {
                        Label("Gain", systemImage: "slider.horizontal.3")
                            .font(.headline)
                        HStack {
                            Slider(value: $booth.gain, in: 0 ... 1, step: 0.01)
                            Text(String(format: "%.2f", booth.gain))
                                .font(.body.monospacedDigit())
                                .frame(width: 44, alignment: .trailing)
                        }
                        Text("Live on 127.0.0.1:9201 · /emc2/gain")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                        Text("If wash stays dark: Privacy → Microphone → Python 3.14 + Emc2Panel")
                            .font(.caption2)
                            .foregroundStyle(.tertiary)
                    }
                    .padding(.vertical, 4)
                }
                .transition(.opacity.combined(with: .move(edge: .top)))
            }

            if !booth.lastLog.isEmpty {
                Text(booth.lastLog)
                    .font(.caption)
                    .foregroundStyle(booth.lastLog.contains("exited") ? .red : .secondary)
                    .lineLimit(3)
                    .textSelection(.enabled)
            }
        }
        .padding(20)
        .animation(.easeInOut(duration: 0.2), value: booth.showAudioPanel)
    }

    @ViewBuilder
    private func serviceButton(
        title: String,
        subtitle: String,
        running: Bool,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            VStack(alignment: .leading, spacing: 4) {
                HStack {
                    Circle()
                        .fill(running ? Color.green : Color.secondary.opacity(0.4))
                        .frame(width: 8, height: 8)
                    Text(title)
                        .font(.headline)
                }
                Text(subtitle)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.leading)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
            .background(running ? Color.accentColor.opacity(0.12) : Color.primary.opacity(0.06))
            .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))
        }
        .buttonStyle(.plain)
    }
}

#Preview {
    ContentView()
        .environmentObject(BoothModel())
}