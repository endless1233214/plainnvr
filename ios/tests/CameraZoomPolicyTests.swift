import Foundation

// Run with swiftc PlainNVRiPhone/PlainNVRiPhone/Models.swift tests/CameraZoomPolicyTests.swift
// from the ios directory, then execute the resulting binary.
@main
struct CameraZoomPolicyTests {
    static func main() throws {
        try check("legacy fixed", expected: .digital)
        try check("PTZ disabled", enabled: false, features: ["zoom"], setting: "hardware", expected: .digital)
        try check("enabled without discovery", enabled: true, type: "onvif", expected: .digital)
        try check("empty discovery", enabled: true, type: "onvif", features: [], expected: .digital)
        try check("pan and tilt only", enabled: true, type: "onvif", features: ["pt", "home"], expected: .digital)
        try check("known pan and tilt with saved hardware setting", enabled: true, type: "onvif", features: ["pt"], setting: "hardware", expected: .digital)
        try check("direct stepper", enabled: true, type: "victure_direct", features: ["zoom"], setting: "hardware", expected: .digital)
        try check("discovered optical zoom", enabled: true, type: "onvif", features: ["pt", "zoom"], setting: "auto", expected: .hardware)
        try check("configured DVRIP optical zoom", enabled: true, type: "victure_dvrip", features: ["zoom"], expected: .hardware)
        try check("explicit optical zoom on old server", enabled: true, type: "onvif", setting: "hardware", expected: .hardware)
        try check("manual digital choice", enabled: true, type: "onvif", features: ["zoom"], setting: "digital", expected: .digital)
        try check("zoom disabled", enabled: true, type: "onvif", features: ["zoom"], setting: "none", expected: .none)
        print("Camera zoom policy checks passed")
    }

    private static func check(
        _ name: String,
        enabled: Bool? = nil,
        type: String? = nil,
        features: [String]? = nil,
        setting: String? = nil,
        expected: LiveZoomMode
    ) throws {
        var response: [String: Any] = [
            "id": name, "name": name, "enabled": true, "segment_seconds": 300, "retention_days": 14
        ]
        response["ptz_enabled"] = enabled
        response["ptz_type"] = type
        response["ptz_features"] = features
        response["ptz_zoom_mode"] = setting

        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let camera = try decoder.decode(Camera.self, from: JSONSerialization.data(withJSONObject: response))
        precondition(camera.resolvedZoomMode == expected, "Unexpected zoom mode for \(name)")
    }
}
