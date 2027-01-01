import Foundation

@main
struct MacLivePolicyTests {
    static func main() {
        typealias Policy = MacLivePolicy
        precondition(Policy.handoff(nativeVideo: false, nativeAudio: true, hlsAudio: .present) == .wait)
        precondition(Policy.handoff(nativeVideo: true, nativeAudio: true, hlsAudio: .present) == .useWebRTC)
        precondition(Policy.handoff(nativeVideo: true, nativeAudio: false, hlsAudio: .present) == .keepHLS)
        precondition(Policy.handoff(nativeVideo: true, nativeAudio: false, hlsAudio: .unknown) == .wait)
        precondition(Policy.handoff(nativeVideo: true, nativeAudio: false, hlsAudio: .absent) == .useWebRTC)
        precondition(Policy.handoff(nativeVideo: true, nativeAudio: false, hlsAudio: .unavailable) == .useWebRTC)
        precondition(Policy.scale(0.25) == 1)
        precondition(Policy.scale(20) == 6)
        precondition(Policy.scale(.infinity) == 1)
        let viewport = CGSize(width: 1600, height: 900)
        let drag = CGSize(width: 2000, height: -2000)
        precondition(Policy.offset(drag, zoom: 1, size: viewport, rotation: 0) == .zero)
        precondition(Policy.offset(drag, zoom: 2, size: viewport, rotation: 0) == CGSize(width: 800, height: -450))
        precondition(Policy.offset(drag, zoom: 2, size: CGSize(width: 800, height: 450), rotation: 0) == CGSize(width: 400, height: -225))
        precondition(Policy.fitScale(rotation: 90, size: viewport) == 0.5625)
        precondition(Policy.offset(drag, zoom: 2, size: viewport, rotation: 90) == CGSize(width: 0, height: -450))
        precondition(Policy.offset(drag, zoom: 4, size: .zero, rotation: 270) == .zero)
        print("15 Mac live policy checks passed")
    }
}
