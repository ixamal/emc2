import Foundation

enum Emc2Paths {
    static var repoRoot: URL {
        if let custom = UserDefaults.standard.string(forKey: "emc2RepoRoot"), !custom.isEmpty {
            return URL(fileURLWithPath: custom)
        }
        return FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("github/ixamal/emc2", isDirectory: true)
    }

    static var python: URL {
        repoRoot.appendingPathComponent(".venv/bin/python3")
    }

    static let defaultDmxDevice = "/dev/cu.usbmodem001A19380E301"
    static let defaultAudioDevice = "rekordbox Aggregate Device"
}