import Foundation
import Darwin

/// Minimal OSC float messages on loopback (emc² bus + control port).
enum OSCControl {
    static let host = "127.0.0.1"
    static let busPort: UInt16 = 9200
    static let controlPort: UInt16 = 9201
    static let gainAddress = "/emc2/gain"
    static let audioRmsAddress = "/audio/rms"

    static func sendGain(_ value: Double) {
        sendFloat(address: gainAddress, port: controlPort, value: value)
    }

    /// Same as `emc2 ping --rms 0.8 --count 20 --interval 0.15`
    static func pingBurst(rms: Double = 0.8, count: Int = 20, intervalMs: UInt64 = 150) async {
        for _ in 0 ..< count {
            sendFloat(address: audioRmsAddress, port: busPort, value: rms)
            try? await Task.sleep(nanoseconds: intervalMs * 1_000_000)
        }
    }

    static func sendFloat(address: String, port: UInt16, value: Double) {
        let clipped = Float(max(0, min(1, value)))
        var data = Data()
        data.append(pad(address))
        data.append(pad(",f"))
        var be = clipped.bitPattern.bigEndian
        withUnsafeBytes(of: &be) { data.append(contentsOf: $0) }

        var addr = sockaddr_in()
        addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        addr.sin_family = sa_family_t(AF_INET)
        addr.sin_port = port.bigEndian
        inet_pton(AF_INET, host, &addr.sin_addr)

        let fd = socket(AF_INET, SOCK_DGRAM, 0)
        guard fd >= 0 else { return }
        defer { close(fd) }

        data.withUnsafeBytes { buf in
            let dst = sockaddr_in(
                sin_len: addr.sin_len,
                sin_family: addr.sin_family,
                sin_port: addr.sin_port,
                sin_addr: addr.sin_addr,
                sin_zero: addr.sin_zero
            )
            var copy = dst
            withUnsafePointer(to: &copy) { ptr in
                ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { sa in
                    _ = sendto(fd, buf.baseAddress, buf.count, 0, sa, socklen_t(dst.sin_len))
                }
            }
        }
    }

    private static func pad(_ string: String) -> Data {
        var data = Data(string.utf8)
        data.append(0)
        while data.count % 4 != 0 { data.append(0) }
        return data
    }
}