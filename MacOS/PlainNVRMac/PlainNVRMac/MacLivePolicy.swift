import Foundation

// Keep geometry and transport selection testable without a player or camera.
enum MacLivePolicy {
    enum HLSAudio: Equatable { case unknown, present, absent, unavailable }
    enum Handoff: Equatable { case wait, keepHLS, useWebRTC }

    static func handoff(nativeVideo: Bool, nativeAudio: Bool, hlsAudio: HLSAudio) -> Handoff {
        guard nativeVideo else { return .wait }
        if nativeAudio { return .useWebRTC }
        switch hlsAudio {
        case .unknown: return .wait
        case .present: return .keepHLS
        case .absent, .unavailable: return .useWebRTC
        }
    }

    static func scale(_ value: CGFloat) -> CGFloat {
        guard value.isFinite else { return 1 }
        return min(max(value, 1), 6)
    }

    static func fitScale(rotation: Int, size: CGSize) -> CGFloat {
        guard rotation == 90 || rotation == 270, size.width > 0, size.height > 0 else { return 1 }
        return min(size.width / size.height, size.height / size.width)
    }

    static func offset(_ value: CGSize, zoom: CGFloat, size: CGSize, rotation: Int) -> CGSize {
        guard zoom > 1, size.width > 0, size.height > 0 else { return .zero }
        let swapped = rotation == 90 || rotation == 270
        let fit = fitScale(rotation: rotation, size: size)
        let width = (swapped ? size.height : size.width) * fit * zoom
        let height = (swapped ? size.width : size.height) * fit * zoom
        let maxX = max(0, (width - size.width) / 2)
        let maxY = max(0, (height - size.height) / 2)
        return CGSize(width: min(max(value.width, -maxX), maxX),
                      height: min(max(value.height, -maxY), maxY))
    }
}
