import SwiftUI

@main
struct Emc2PanelApp: App {
    @NSApplicationDelegateAdaptor private var appDelegate: AppDelegate
    @StateObject private var booth = BoothModel()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(booth)
                .frame(minWidth: 360, minHeight: 280)
                .onAppear { appDelegate.booth = booth }
        }
        .windowResizability(.contentSize)
    }
}