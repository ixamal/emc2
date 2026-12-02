import SwiftUI

@main
struct Emc2PanelApp: App {
    @StateObject private var booth = BoothModel()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(booth)
                .frame(minWidth: 360, minHeight: 280)
        }
        .windowResizability(.contentSize)
    }
}