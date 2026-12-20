import Foundation

// Compiles the unchanged app Model/Client/ViewModel sources on the macOS host.
// The only HTTP destination is the separate test fixture on IPv4 loopback.
@main
@MainActor
struct PTZClientTests {
    struct Event: Decodable {
        let camera: String
        let action: String
        let phase: String
        let lease: String?
        let sequence: Int?
        let duration: Int?
    }
    struct Snapshot: Decodable { let events: [Event]; let active: Int }
    struct Failure: Error, CustomStringConvertible { let description: String }
    static var address = ""

    static func require(_ condition: Bool, _ message: String) throws {
        if !condition { throw Failure(description: message) }
    }
    static func state() async throws -> Snapshot {
        let (data, _) = try await URLSession.shared.data(from: URL(string: address + "/fixture/state")!)
        return try JSONDecoder().decode(Snapshot.self, from: data)
    }
    static func wait(_ label: String, _ condition: () async throws -> Bool) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !(try await condition()) {
            if clock.now >= deadline { throw Failure(description: "Timed out: " + label) }
            try await Task.sleep(for: .milliseconds(20))
        }
    }
    static func reset(_ config: [String: Int] = [:]) async throws {
        try await wait("fixture idle") { try await state().active == 0 }
        var request = URLRequest(url: URL(string: address + "/fixture/reset")!)
        request.httpMethod = "POST"
        request.httpBody = try JSONSerialization.data(withJSONObject: config)
        let (_, response) = try await URLSession.shared.data(for: request)
        try require((response as? HTTPURLResponse)?.statusCode == 200, "Fixture reset failed")
    }
    static func requests(_ action: String) async throws -> [Event] {
        try await state().events.filter { $0.phase == "request" && $0.action == action }
    }

    static func main() async throws {
        guard CommandLine.arguments.count == 2,
              let url = URL(string: CommandLine.arguments[1]), url.scheme == "http",
              url.host == "127.0.0.1", url.port != nil else {
            throw Failure(description: "An explicit loopback fixture URL is required")
        }
        address = url.absoluteString
        let suite = "PlainNVR.PTZ.CI." + UUID().uuidString
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        let model = PlainNVRViewModel(defaults: defaults)
        try require(model.serverAddress.isEmpty, "Fresh app must have no server target")
        model.restoreSavedSession()
        try require(model.connectionAttempt == nil, "Fresh app must not restore a network session")
        print("PASS fresh defaults have no network target")
        model.serverAddress = address
        model.testConnection()
        try await wait("synthetic authenticated connection") { model.connectionState == .signedIn }
        defer { model.cancelPTZ() }

        try await reset()
        model.beginPTZ(action: "left")
        try await wait("renewable hold") { try await requests("left").count >= 2 }
        model.cancelPTZ()
        try await wait("scoped Stop") { try await requests("stop").count == 1 }
        let moves = try await requests("left")
        let stops = try await requests("stop")
        try require(moves.allSatisfy { $0.camera == "one" && $0.duration == 300 && $0.lease != nil }, "Hold must stay bounded and leased")
        try require(moves.enumerated().allSatisfy { $0.offset == $0.element.sequence }, "Renewal sequence must increase")
        try require(stops[0].lease == moves[0].lease, "Stop must use the captured lease")
        print("PASS renewable hold, sequence, bounded duration and scoped release")

        try await reset(["lease_delay_ms": 250])
        model.beginPTZ(action: "left")
        try await wait("pending lease") { try await requests("lease").count == 1 }
        model.cancelPTZ()
        try await wait("Stop after delayed lease") { try await requests("stop").count == 1 }
        try require(try await requests("left").isEmpty, "Release before lease must prevent movement")
        print("PASS release before delayed lease sends no movement")

        try await reset(["move_delay_ms": 350])
        model.beginPTZ(action: "left")
        try await wait("delayed movement response") { try await requests("left").count == 1 }
        model.selectedCameraID = "two"
        try await wait("camera switch Stop") { try await requests("stop").count == 1 }
        let switched = try await state().events
        try require(switched.filter { $0.phase == "request" }.allSatisfy { $0.camera == "one" }, "Switch must not retarget Stop")
        try require(!switched.contains { $0.action == "left" && $0.phase == "response" }, "Stop must not wait for movement response")
        print("PASS camera switching stops captured camera before pending response")

        try await reset(["fail_stops": 1])
        model.selectedCameraID = "one"
        model.beginPTZ(action: "left")
        try await wait("movement before failed Stop") { try await requests("left").count == 1 }
        model.cancelPTZ()
        try await wait("visible Stop failure") { model.failedPTZStops.count == 1 }
        let countBefore = try await requests("lease").count
        model.beginPTZ(action: "right")
        try await Task.sleep(for: .milliseconds(180))
        try require(try await requests("lease").count == countBefore, "Failed Stop must block same-camera movement")
        let failure = model.failedPTZStops[0]
        model.selectedCameraID = "two"
        await model.retryFailedPTZStop(id: failure.id)
        try require(model.failedPTZStops.isEmpty, "Explicit successful retry must clear pending failure")
        let retries = try await requests("stop")
        try require(retries.count == 2 && retries.allSatisfy { $0.camera == "one" }, "Retry must keep original camera")
        try require(retries[0].lease != nil && retries[1].lease == nil, "Only deliberate recovery uses explicit unleased Stop")
        print("PASS failed-Stop hold and captured explicit retry after camera switch")

        try await reset(["drop_movement_response": 1])
        let client = try PlainNVRClient(serverAddress: address)
        do {
            try await client.sendPTZ(cameraID: "one", action: "left", speed: 0.1, durationMs: 80)
            throw Failure(description: "Dropped response unexpectedly succeeded")
        } catch is Failure { throw Failure(description: "Dropped response unexpectedly succeeded") }
        catch { /* Expected transport failure; never log credentials or request headers. */ }
        try require(try await requests("left").count == 1, "Uncertain PTZ delivery must not retry movement")
        print("PASS dropped movement response is not automatically retried")
        print("PASS 6 host Swift PTZ/default-state scenarios; no physical-camera qualification")
    }
}
