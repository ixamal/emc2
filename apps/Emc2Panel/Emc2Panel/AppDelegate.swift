import AppKit

final class AppDelegate: NSObject, NSApplicationDelegate {
    weak var booth: BoothModel?

    func applicationWillTerminate(_ notification: Notification) {
        booth?.shutdownAll()
    }
}