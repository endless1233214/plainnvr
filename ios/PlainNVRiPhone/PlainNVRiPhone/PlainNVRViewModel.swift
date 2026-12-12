import Foundation
import Photos
import SwiftUI

enum PlainNVRConnectionState: Equatable {
    case signedOut
    case setupRequired
    case signedIn
}

enum PlainNVRConnectionAttempt {
    case restore
    case test
    case signIn

    var label: String {
        switch self {
        case .restore: "Restoring session…"
        case .test: "Checking server…"
        case .signIn: "Signing in…"
        }
    }
}

@MainActor
final class PlainNVRViewModel: ObservableObject {
    private static let serverDefaultsKey = "PlainNVRServerAddress"
    private static let connectionDeadline: Duration = .seconds(8)
    // Credential verification may take longer on a busy server.
    private static let signInDeadline: Duration = .seconds(26)

    @Published var serverAddress: String {
        didSet {
            guard serverAddress != oldValue else { return }
            cancelConnectionAttempt()
            connectionMessage = nil
            if connectionState != .signedIn {
                authState = nil
                connectionState = .signedOut
            }
        }
    }
    @Published var username = ""
    @Published var password = ""
    @Published var isBusy = false
    @Published var errorMessage: String?
    @Published private(set) var connectionState: PlainNVRConnectionState = .signedOut
    @Published private(set) var connectionAttempt: PlainNVRConnectionAttempt?
    @Published private(set) var connectionMessage: String?
    @Published private(set) var authState: AuthState?
    @Published private(set) var status: StatusResponse?
    @Published private(set) var coverage: RecordingCoverage?
    @Published private(set) var segments: [RecordingSegment] = []
    @Published var selectedCameraID: String?
    @Published var selectedRecordingDate = Date()
    @Published var activeSegment: RecordingSegment?
    @Published var livePlaybackEnabled = true
    @Published var liveStatusMessage: String?
    @Published private(set) var liveReloadID = 0

    private let defaults: UserDefaults
    private var client: PlainNVRClient?
    private var attemptID: UUID?
    private var connectionTask: Task<Void, Never>?
    private var didCheckSavedSession = false

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        serverAddress = defaults.string(forKey: Self.serverDefaultsKey) ?? ""
    }

    var cameras: [Camera] {
        status?.cameras ?? []
    }

    var selectedCamera: Camera? {
        guard let selectedCameraID else { return cameras.first }
        return cameras.first { $0.id == selectedCameraID } ?? cameras.first
    }

    var currentUsername: String {
        status?.username ?? authState?.username ?? username
    }

    var setupRequired: Bool {
        authState?.setupRequired == true || connectionState == .setupRequired
    }

    var selectedDateString: String {
        PlainNVRFormat.apiDate(selectedRecordingDate)
    }

    func restoreSavedSession() {
        guard !didCheckSavedSession else { return }
        didCheckSavedSession = true
        let saved = defaults.string(forKey: Self.serverDefaultsKey)
        guard let saved, !saved.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              saved == serverAddress, connectionAttempt == nil else { return }
        startConnectionAttempt(.restore)
    }

    func testConnection() {
        startConnectionAttempt(.test)
    }

    func connectOrSignIn() {
        startConnectionAttempt(.signIn)
    }

    func cancelConnectionAttempt() {
        attemptID = nil
        connectionTask?.cancel()
        connectionTask = nil
        connectionAttempt = nil
    }

    private func startConnectionAttempt(_ operation: PlainNVRConnectionAttempt) {
        cancelConnectionAttempt()
        connectionMessage = nil
        let address = serverAddress
        let enteredUsername = username.trimmingCharacters(in: .whitespacesAndNewlines)
        let enteredPassword = password
        let id = UUID()
        attemptID = id
        connectionAttempt = operation
        connectionTask = Task { [weak self] in
            guard let self else { return }
            await performConnectionAttempt(
                operation, id: id, address: address, username: enteredUsername, password: enteredPassword
            )
        }
    }

    private struct ConnectionResult {
        let auth: AuthState
        let status: StatusResponse?
        let needsCredentials: Bool
    }

    private func performConnectionAttempt(
        _ operation: PlainNVRConnectionAttempt, id: UUID, address: String, username enteredUsername: String,
        password enteredPassword: String
    ) async {
        defer {
            if attemptID == id {
                attemptID = nil
                connectionTask = nil
                connectionAttempt = nil
            }
        }

        do {
            try Task.checkCancellation()
            let attempt = try PlainNVRClient(serverAddress: address, traffic: .interactiveConnection)
            defer { attempt.cancelInteractiveRequests() }
            let hasCredentials = !enteredUsername.isEmpty && !enteredPassword.isEmpty
            let deadline = operation == .signIn && hasCredentials ? Self.signInDeadline : Self.connectionDeadline
            let result = try await withThrowingTaskGroup(of: ConnectionResult.self) { group in
                group.addTask {
                    if operation == .test {
                        let health = try await attempt.health()
                        guard health.ok else { throw PlainNVRClientError.invalidResponse }
                    }

                    var auth = try await attempt.authState()
                    var needsCredentials = false
                    if operation == .signIn, !auth.authenticated {
                        if enteredUsername.isEmpty || enteredPassword.isEmpty {
                            needsCredentials = true
                        } else {
                            try Task.checkCancellation()
                            let response = try await attempt.login(
                                username: enteredUsername, password: enteredPassword, setupRequired: auth.setupRequired
                            )
                            guard response.ok else { throw PlainNVRClientError.invalidResponse }
                            auth = AuthState(authenticated: true, setupRequired: false, username: response.username)
                        }
                    }

                    let status = auth.authenticated ? try await attempt.status() : nil
                    return ConnectionResult(auth: auth, status: status, needsCredentials: needsCredentials)
                }
                group.addTask {
                    try await Task.sleep(for: deadline)
                    throw PlainNVRClientError.server("PlainNVR did not respond in time. Check the address and connection, then try again.")
                }
                defer { group.cancelAll() }
                guard let result = try await group.next() else { throw CancellationError() }
                return result
            }
            guard attemptID == id, !Task.isCancelled else { return }

            let acceptedClient = try PlainNVRClient(serverAddress: address)
            attempt.commitInteractiveCookies()
            client = result.auth.authenticated ? acceptedClient : nil
            defaults.set(acceptedClient.serverAddress, forKey: Self.serverDefaultsKey)
            authState = result.auth
            if let username = result.auth.username {
                self.username = username
            }
            if result.auth.authenticated, password == enteredPassword {
                password = ""
            }
            if let status = result.status {
                applyStatus(status)
            } else {
                status = nil
                selectedCameraID = nil
            }
            connectionState = result.auth.authenticated ? .signedIn : (result.auth.setupRequired ? .setupRequired : .signedOut)

            if result.needsCredentials {
                connectionMessage = "Enter your PlainNVR username and password."
            } else if operation == .test {
                connectionMessage = result.auth.authenticated
                    ? "PlainNVR is reachable and signed in."
                    : (result.auth.setupRequired
                        ? "PlainNVR is reachable. Create the first account to continue."
                        : "PlainNVR is reachable. Sign in to continue.")
            }
        } catch {
            guard attemptID == id, !Task.isCancelled, !(error is CancellationError) else { return }
            connectionMessage = userFacingError(error)
        }
    }

    func refreshAll(includeRecordings: Bool = false) async {
        await runBusy {
            do {
                guard let client else { return }
                try await refreshStatus(using: client)
                if includeRecordings {
                    await refreshCoverageAndSegments()
                }
            } catch {
                errorMessage = userFacingError(error)
            }
        }
    }

    func refreshCoverageAndSegments() async {
        do {
            try await refreshCoverage()
            try await refreshSegments()
        } catch {
            errorMessage = userFacingError(error)
        }
    }

    func refreshCoverage() async throws {
        guard let client = client, let camera = selectedCamera else {
            coverage = nil
            return
        }
        coverage = try await client.coverage(cameraID: camera.id)
    }

    func refreshSegments() async throws {
        guard let client = client, let camera = selectedCamera else {
            segments = []
            return
        }
        segments = try await client.segments(cameraID: camera.id, date: selectedDateString)
    }

    func loadRecordingBrowserIfNeeded() async {
        guard coverage == nil, segments.isEmpty, selectedCamera != nil else { return }
        await refreshCoverageAndSegments()
    }

    func selectCamera(_ cameraID: String, loadRecordings: Bool = false) async {
        selectedCameraID = cameraID
        coverage = nil
        segments = []
        bumpLiveReload()
        if loadRecordings {
            await refreshCoverageAndSegments()
        }
    }

    func setLivePlaybackEnabled(_ enabled: Bool) async {
        livePlaybackEnabled = enabled
        if enabled {
            bumpLiveReload()
        } else {
            await stopLiveStream()
        }
    }

    func restartLiveStream() async {
        livePlaybackEnabled = true
        liveStatusMessage = "Reconnecting live view..."
        bumpLiveReload()
    }

    func stopLiveStream() async {
        do {
            if let client, let camera = selectedCamera {
                try await client.stopLive(cameraID: camera.id)
            }
            livePlaybackEnabled = false
            liveStatusMessage = nil
        } catch {
            errorMessage = userFacingError(error)
        }
    }

    func sendPTZ(
        action: String,
        continuous: Bool = false,
        presetToken: String? = nil
    ) async {
        do {
            guard let client, let camera = selectedCamera else {
                throw PlainNVRClientError.invalidServerURL
            }
            guard camera.supportsPTZ else {
                throw PlainNVRClientError.server("PTZ is not enabled for this camera.")
            }
            let durationMs = ["stop", "home"].contains(action) ? 0 : 300
            try await client.sendPTZ(
                cameraID: camera.id,
                action: action,
                speed: camera.ptzSpeed ?? 0.55,
                durationMs: durationMs,
                continuous: continuous,
                presetToken: presetToken
            )
        } catch {
            errorMessage = userFacingError(error)
        }
    }

    func sendHardwareZoom(_ action: String, cameraID: String) async {
        guard let camera = selectedCamera,
              camera.id == cameraID,
              camera.resolvedZoomMode == .hardware else { return }
        await sendPTZ(action: action)
    }

    func beginPTZ(action: String) async {
        await sendPTZ(action: action, continuous: true)
    }

    func stopPTZ() async {
        await sendPTZ(action: "stop")
    }

    func goToPreset(_ preset: PTZPreset) async {
        await sendPTZ(action: "preset", presetToken: preset.token)
    }

    func diagnoseLiveStream() async {
        liveStatusMessage = "Live view prefers native WebRTC and falls back to HLS when needed."
    }

    func updateLivePlayerStatus(_ message: String?) {
        liveStatusMessage = message
    }

    func updateLivePlayerFailure(_ message: String) {
        liveStatusMessage = message
    }

    func setRecorderRunning(_ running: Bool, camera: Camera) async {
        do {
            guard let client else { throw PlainNVRClientError.invalidServerURL }
            if running {
                try await client.startRecorder(cameraID: camera.id)
            } else {
                try await client.stopRecorder(cameraID: camera.id)
            }
            try await refreshStatus(using: client)
        } catch {
            errorMessage = userFacingError(error)
        }
    }

    func restartRecorder(camera: Camera) async {
        do {
            guard let client else { throw PlainNVRClientError.invalidServerURL }
            try await client.restartRecorder(cameraID: camera.id)
            try await refreshStatus(using: client)
        } catch {
            errorMessage = userFacingError(error)
        }
    }

    func logout() async {
        cancelConnectionAttempt()
        await runBusy {
            let signedInClient = client
            do {
                if let client {
                    try await client.logout()
                }
            } catch {
                errorMessage = userFacingError(error)
            }

            guard client === signedInClient else { return }
            client = nil
            authState = nil
            status = nil
            coverage = nil
            segments = []
            activeSegment = nil
            livePlaybackEnabled = true
            password = ""
            connectionState = .signedOut
        }
    }

    func liveURL(for camera: Camera) -> URL? {
        guard livePlaybackEnabled else { return nil }
        return client?.liveStreamURL(
            camera: camera,
            streamToken: status?.streamToken ?? "",
            reloadID: liveReloadID
        )
    }

    func playbackURL(for segment: RecordingSegment) -> URL? {
        client?.mediaURL(path: segment.url, streamToken: status?.streamToken ?? "")
    }

    func downloadSegment(_ segment: RecordingSegment) async throws -> URL {
        guard let client else {
            throw PlainNVRClientError.invalidServerURL
        }
        return try await client.downloadSegment(segment, streamToken: status?.streamToken ?? "")
    }

    func saveSegmentToPhotos(_ segment: RecordingSegment) async throws {
        let fileURL = try await downloadSegment(segment)
        try await PhotoLibrarySaver.saveVideo(fileURL)
    }

    private func bumpLiveReload() {
        liveReloadID &+= 1
    }

    private func refreshStatus(using client: PlainNVRClient) async throws {
        let response = try await client.status()
        guard self.client === client else { return }
        applyStatus(response)
    }

    private func applyStatus(_ response: StatusResponse) {
        status = response

        if let selectedCameraID, response.cameras.contains(where: { $0.id == selectedCameraID }) {
            return
        }
        selectedCameraID = response.cameras.first?.id
    }

    private func runBusy(_ operation: () async -> Void) async {
        guard !isBusy else { return }
        isBusy = true
        errorMessage = nil
        await operation()
        isBusy = false
    }

    private func userFacingError(_ error: Error) -> String {
        if let localized = error as? LocalizedError, let description = localized.errorDescription {
            return description
        }
        return error.localizedDescription
    }
}

enum PhotoLibrarySaver {
    static func saveVideo(_ fileURL: URL) async throws {
        let status = await PHPhotoLibrary.requestAuthorization(for: .addOnly)
        guard status == .authorized || status == .limited else {
            throw PlainNVRClientError.server("Photos access is needed to save video.")
        }

        try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
            PHPhotoLibrary.shared().performChanges {
                PHAssetChangeRequest.creationRequestForAssetFromVideo(atFileURL: fileURL)
            } completionHandler: { success, error in
                if let error {
                    continuation.resume(throwing: error)
                } else if success {
                    continuation.resume()
                } else {
                    continuation.resume(throwing: PlainNVRClientError.server("Photos did not save the video."))
                }
            }
        }
    }
}
