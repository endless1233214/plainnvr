import Foundation

enum PlainNVRClientError: LocalizedError {
    case invalidServerURL
    case invalidResponse
    case server(String)
    case emptyBody

    var errorDescription: String? {
        switch self {
        case .invalidServerURL:
            return "Enter a valid PlainNVR server URL."
        case .invalidResponse:
            return "PlainNVR returned an invalid response."
        case .server(let message):
            return message
        case .emptyBody:
            return "PlainNVR returned an empty response."
        }
    }
}

struct OKResponse: Decodable {
    let ok: Bool
}

struct PTZLeaseResponse: Decodable {
    let lease: String
}

struct PTZCommandRequest: Encodable {
    let action: String
    let speed: Double
    let durationMs: Int
    let continuous: Bool?
    let presetToken: String?
    let lease: String?
    let sequence: Int?

    enum CodingKeys: String, CodingKey {
        case action
        case speed
        case durationMs = "duration_ms"
        case continuous
        case presetToken = "preset_token"
        case lease, sequence
    }
}

final class PlainNVRClient {
    enum Traffic {
        case regular
        case interactiveConnection
    }

    private static let connectionRequestTimeout: TimeInterval = 5
    private static let credentialRequestTimeout: TimeInterval = 16

    let baseURL: URL
    let serverAddress: String

    private let traffic: Traffic
    private let session: URLSession
    private let startingCookies: [HTTPCookie]
    private let decoder: JSONDecoder
    private let encoder = JSONEncoder()

    init(serverAddress: String, traffic: Traffic = .regular) throws {
        let normalized = try Self.normalizedServerAddress(serverAddress)
        guard let url = URL(string: normalized) else {
            throw PlainNVRClientError.invalidServerURL
        }

        self.baseURL = url
        self.serverAddress = normalized

        self.traffic = traffic
        let configuration: URLSessionConfiguration
        switch traffic {
        case .regular:
            configuration = .default
            configuration.waitsForConnectivity = true
            configuration.timeoutIntervalForRequest = 12
            configuration.timeoutIntervalForResource = 120
            configuration.httpCookieStorage = .shared
            startingCookies = []
        case .interactiveConnection:
            configuration = .ephemeral
            configuration.waitsForConnectivity = false
            configuration.timeoutIntervalForRequest = Self.connectionRequestTimeout
            configuration.timeoutIntervalForResource = Self.credentialRequestTimeout
            startingCookies = HTTPCookieStorage.shared.cookies(for: url) ?? []
            for cookie in startingCookies {
                configuration.httpCookieStorage?.setCookie(cookie)
            }
        }
        configuration.httpShouldSetCookies = true
        configuration.httpCookieAcceptPolicy = .always
        self.session = URLSession(configuration: configuration)

        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        self.decoder = decoder
    }

    // Only the accepted connection attempt may update the app's saved session.
    func commitInteractiveCookies() {
        guard traffic == .interactiveConnection else { return }
        let current = session.configuration.httpCookieStorage?.cookies(for: baseURL) ?? []
        let shared = HTTPCookieStorage.shared
        for cookie in startingCookies where !current.contains(where: {
            $0.name == cookie.name && $0.domain == cookie.domain && $0.path == cookie.path
        }) {
            shared.deleteCookie(cookie)
        }
        for cookie in current {
            shared.setCookie(cookie)
        }
    }

    func cancelInteractiveRequests() {
        guard traffic == .interactiveConnection else { return }
        session.invalidateAndCancel()
    }

    static func normalizedServerAddress(_ value: String) throws -> String {
        var trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { throw PlainNVRClientError.invalidServerURL }

        if !trimmed.contains("://") {
            trimmed = "http://\(trimmed)"
        }

        guard var components = URLComponents(string: trimmed),
              let scheme = components.scheme?.lowercased(),
              ["http", "https"].contains(scheme),
              let host = components.host,
              !host.isEmpty
        else {
            throw PlainNVRClientError.invalidServerURL
        }

        if let lastOctet = host.split(separator: ".").last,
           host.split(separator: ".").count == 4,
           lastOctet == "0" || lastOctet == "255" {
            throw PlainNVRClientError.server("\(host) looks like a network or broadcast address. Use the PlainNVR server IP, usually 192.168.1.172.")
        }

        components.scheme = scheme
        while components.path.hasSuffix("/") && components.path != "/" {
            components.path.removeLast()
        }
        if components.path == "/" {
            components.path = ""
        }

        guard let url = components.url else {
            throw PlainNVRClientError.invalidServerURL
        }
        var normalized = url.absoluteString
        while normalized.hasSuffix("/") {
            normalized.removeLast()
        }
        return normalized
    }

    func authState() async throws -> AuthState {
        try await get("/api/auth/state")
    }

    func health() async throws -> OKResponse {
        try await get("/api/health")
    }

    func login(username: String, password: String, setupRequired: Bool) async throws -> AuthResponse {
        let endpoint = setupRequired ? "/api/auth/setup" : "/api/auth/login"
        let timeout = traffic == .interactiveConnection ? Self.credentialRequestTimeout : nil
        return try await post(endpoint, body: ["username": username, "password": password], timeout: timeout)
    }

    func logout() async throws {
        let _: OKResponse = try await post("/api/auth/logout", body: [String: String]())
    }

    func status() async throws -> StatusResponse {
        try await get("/api/status")
    }

    func coverage(cameraID: String) async throws -> RecordingCoverage {
        let path = "/api/coverage?camera_id=\(cameraID.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? cameraID)"
        let response: CoverageResponse = try await get(path)
        return response.coverage
    }

    func segments(cameraID: String, date: String) async throws -> [RecordingSegment] {
        let encodedCamera = cameraID.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? cameraID
        let encodedDate = date.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? date
        let response: SegmentsResponse = try await get("/api/segments?camera_id=\(encodedCamera)&date=\(encodedDate)")
        return response.segments
    }

    func absoluteURL(for serverPath: String) -> URL? {
        URL(string: serverPath, relativeTo: baseURL)?.absoluteURL
    }

    func liveStreamURL(
        camera: Camera,
        streamToken: String,
        reloadID: Int
    ) -> URL? {
        let path = "/live/\(camera.id)/stream.m3u8"
        guard let rootURL = absoluteURL(for: path),
              var components = URLComponents(url: rootURL, resolvingAgainstBaseURL: false)
        else {
            return nil
        }

        var items = [
            URLQueryItem(name: "reload", value: String(reloadID))
        ]

        if !streamToken.isEmpty {
            items.append(URLQueryItem(name: "token", value: streamToken))
        }

        components.queryItems = items
        return components.url
    }

    func mediaURL(path: String, streamToken: String) -> URL? {
        urlWithOptionalToken(path: path, streamToken: streamToken)
    }

    func startRecorder(cameraID: String) async throws {
        try await cameraControl(cameraID: cameraID, target: "recorder", action: "start")
    }

    func stopRecorder(cameraID: String) async throws {
        try await cameraControl(cameraID: cameraID, target: "recorder", action: "stop")
    }

    func restartRecorder(cameraID: String) async throws {
        try await cameraControl(cameraID: cameraID, target: "recorder", action: "restart")
    }

    func stopLive(cameraID: String) async throws {
        try await cameraControl(cameraID: cameraID, target: "live", action: "stop")
    }

    func restartLive(cameraID: String) async throws {
        try await cameraControl(cameraID: cameraID, target: "live", action: "restart")
    }

    func sendPTZ(
        cameraID: String,
        action: String,
        speed: Double,
        durationMs: Int = 300,
        continuous: Bool = false,
        presetToken: String? = nil,
        lease: String? = nil,
        sequence: Int? = nil
    ) async throws {
        let _: OKResponse = try await post(
            "/api/cameras/\(cameraID)/ptz",
            body: PTZCommandRequest(
                action: action,
                speed: speed,
                durationMs: durationMs,
                continuous: continuous ? true : nil,
                presetToken: presetToken,
                lease: lease,
                sequence: sequence
            ), retryTransientErrors: false
        )
    }

    func acquirePTZLease(cameraID: String) async throws -> String {
        let response: PTZLeaseResponse = try await post(
            "/api/cameras/\(cameraID)/ptz",
            body: PTZCommandRequest(action: "lease", speed: 0, durationMs: 0,
                                    continuous: nil, presetToken: nil, lease: nil, sequence: nil),
            retryTransientErrors: false
        )
        return response.lease
    }

    func downloadSegment(_ segment: RecordingSegment, streamToken: String) async throws -> URL {
        guard let url = mediaURL(path: segment.url, streamToken: streamToken) else {
            throw PlainNVRClientError.invalidServerURL
        }

        let (temporaryURL, response) = try await session.download(from: url)
        guard let httpResponse = response as? HTTPURLResponse else {
            throw PlainNVRClientError.invalidResponse
        }
        guard (200..<300).contains(httpResponse.statusCode) else {
            throw PlainNVRClientError.server("PlainNVR returned HTTP \(httpResponse.statusCode).")
        }

        let destination = FileManager.default.temporaryDirectory
            .appendingPathComponent(segment.filename, conformingTo: .mpeg4Movie)
        try? FileManager.default.removeItem(at: destination)
        try FileManager.default.moveItem(at: temporaryURL, to: destination)
        return destination
    }

    private func urlWithOptionalToken(path: String, streamToken: String) -> URL? {
        guard let rootURL = absoluteURL(for: path),
              var components = URLComponents(url: rootURL, resolvingAgainstBaseURL: false)
        else {
            return nil
        }

        if !streamToken.isEmpty {
            var items = components.queryItems ?? []
            items.append(URLQueryItem(name: "token", value: streamToken))
            components.queryItems = items
        }
        return components.url
    }

    private func cameraControl(cameraID: String, target: String, action: String) async throws {
        let _: OKResponse = try await post(
            "/api/cameras/\(cameraID)/\(target)/\(action)",
            body: [String: String]()
        )
    }

    private func get<T: Decodable>(_ path: String) async throws -> T {
        try await request(path, method: "GET", bodyData: nil)
    }

    private func post<T: Decodable, Body: Encodable>(
        _ path: String, body: Body, timeout: TimeInterval? = nil, retryTransientErrors: Bool = true
    ) async throws -> T {
        try await request(path, method: "POST", bodyData: encoder.encode(body), timeout: timeout,
                          retryTransientErrors: retryTransientErrors)
    }

    private func request<T: Decodable>(
        _ path: String, method: String, bodyData: Data?, timeout: TimeInterval? = nil,
        retryTransientErrors: Bool = true
    ) async throws -> T {
        guard let url = absoluteURL(for: path) else {
            throw PlainNVRClientError.invalidServerURL
        }

        var request = URLRequest(url: url)
        if traffic == .interactiveConnection {
            request.timeoutInterval = timeout ?? Self.connectionRequestTimeout
        }
        request.httpMethod = method
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        request.cachePolicy = .reloadIgnoringLocalCacheData

        if let bodyData {
            request.httpBody = bodyData
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        }

        let data: Data
        let response: URLResponse
        (data, response) = try await responseData(for: request, retryTransientErrors: retryTransientErrors)
        guard let httpResponse = response as? HTTPURLResponse else {
            throw PlainNVRClientError.invalidResponse
        }

        guard (200..<300).contains(httpResponse.statusCode) else {
            if let serverError = try? decoder.decode(ServerErrorResponse.self, from: data) {
                throw PlainNVRClientError.server(serverError.error)
            }
            throw PlainNVRClientError.server("PlainNVR returned HTTP \(httpResponse.statusCode).")
        }

        guard !data.isEmpty else {
            throw PlainNVRClientError.emptyBody
        }

        return try decoder.decode(T.self, from: data)
    }

    private func responseData(for request: URLRequest, retryTransientErrors: Bool) async throws -> (Data, URLResponse) {
        for attempt in 0..<2 {
            do {
                return try await session.data(for: request)
            } catch let error as URLError {
                if Task.isCancelled || error.code == .cancelled {
                    throw CancellationError()
                }
                // PTZ delivery can be uncertain after a transport error. Only
                // deliberate gesture/coordinator/user actions may issue it again.
                if retryTransientErrors && traffic == .regular && attempt == 0 && Self.shouldRetry(error) {
                    try await Task.sleep(nanoseconds: 350_000_000)
                    continue
                }
                throw PlainNVRClientError.server(Self.userFacingNetworkMessage(error, serverAddress: serverAddress))
            }
        }

        throw PlainNVRClientError.invalidResponse
    }

    private static func shouldRetry(_ error: URLError) -> Bool {
        switch error.code {
        case .networkConnectionLost, .timedOut, .cannotConnectToHost:
            return true
        default:
            return false
        }
    }

    private static func userFacingNetworkMessage(_ error: URLError, serverAddress: String) -> String {
        switch error.code {
        case .timedOut:
            return "PlainNVR did not answer at \(serverAddress). Check the server IP and Wi-Fi, then try again."
        case .cannotConnectToHost, .cannotFindHost, .dnsLookupFailed:
            return "Could not reach PlainNVR at \(serverAddress)."
        case .notConnectedToInternet:
            return "This iPhone is offline. Connect to Wi-Fi or cellular, then try PlainNVR again."
        case .networkConnectionLost:
            if isLocalNetworkAddress(serverAddress) {
                return "iOS lost the local connection to PlainNVR at \(serverAddress). Make sure this iPhone is on the same Wi-Fi and that Settings > Privacy & Security > Local Network allows PlainNVR."
            }
            return "The network connection dropped while talking to PlainNVR."
        default:
            return error.localizedDescription
        }
    }

    private static func isLocalNetworkAddress(_ serverAddress: String) -> Bool {
        guard let host = URLComponents(string: serverAddress)?.host?.lowercased() else {
            return false
        }
        if host == "localhost" || host.hasSuffix(".local") {
            return true
        }

        let octets = host.split(separator: ".").compactMap { Int($0) }
        guard octets.count == 4 else { return false }
        switch (octets[0], octets[1]) {
        case (10, _), (127, _), (169, 254), (192, 168):
            return true
        case (172, 16...31):
            return true
        default:
            return false
        }
    }
}
