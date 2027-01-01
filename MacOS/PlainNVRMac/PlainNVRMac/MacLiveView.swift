import AppKit
import AVKit
import SwiftUI

struct MacLiveView: View {
    @EnvironmentObject private var viewModel: PlainNVRViewModel

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack {
                Picker("Camera", selection: Binding(
                    get: { viewModel.selectedCameraID ?? viewModel.cameras.first?.id ?? "" },
                    set: { id in Task { await viewModel.selectCamera(id) } }
                )) {
                    ForEach(viewModel.cameras) { camera in
                        Text(camera.name).tag(camera.id)
                    }
                }
                .frame(maxWidth: 280)
                Spacer()
                Button { Task { await viewModel.restartLiveStream() } } label: {
                    Label("Reconnect", systemImage: "arrow.clockwise")
                }
            }
            .padding(.horizontal)

            if let camera = viewModel.selectedCamera, let url = viewModel.liveURL(for: camera) {
                MacLivePlayerView(
                    url: url,
                    relayPort: viewModel.status?.go2rtc?.webrtcPort,
                    rotation: camera.normalizedViewRotation,
                    zoomMode: camera.resolvedZoomMode,
                    onHardwareZoom: { action in
                        Task { await viewModel.sendHardwareZoom(action, cameraID: camera.id) }
                    },
                    onStatus: { viewModel.updateLivePlayerStatus($0) }
                )
                .id(camera.id)
                .padding(.horizontal)
            } else {
                ContentUnavailableView("No live camera selected", systemImage: "video.slash")
            }

            if let message = viewModel.liveStatusMessage, !message.isEmpty {
                Label(message, systemImage: "info.circle")
                    .font(.callout)
                    .foregroundStyle(.secondary)
                    .padding(.horizontal)
            }
            Spacer(minLength: 0)
        }
        .padding(.top)
        .navigationTitle("Live")
    }
}

private struct MacLivePlayerView: View {
    let url: URL
    let relayPort: Int?
    let rotation: Int
    let zoomMode: LiveZoomMode
    var onHardwareZoom: (String) -> Void
    var onStatus: (String?) -> Void

    @State private var player = AVPlayer()
    @StateObject private var nativeSession = NativeLiveSession()
    @State private var usingHLS = true
    @State private var hlsPlaying = false
    @State private var isMuted = true
    @State private var active = false
    @State private var scale: CGFloat = 1
    @State private var pan: CGSize = .zero
    @GestureState private var pinch: CGFloat = 1
    @GestureState private var drag: CGSize = .zero
    @State private var handoffTask: Task<Void, Never>?
    @State private var retryTask: Task<Void, Never>?
    @State private var statusObservation: NSKeyValueObservation?
    @State private var stallObserver: NSObjectProtocol?
    @State private var failureObserver: NSObjectProtocol?
    @State private var progressTimer: Timer?
    @State private var lastPlaybackTime: Double?
    @State private var lastProgress = Date()

    var body: some View {
        VStack(spacing: 8) {
            GeometryReader { proxy in
                viewport(size: proxy.size)
            }
            .aspectRatio(16 / 9, contentMode: .fit)
            .clipShape(RoundedRectangle(cornerRadius: 12))

            HStack(spacing: 12) {
                if zoomMode != .none {
                    Button { changeZoom(inward: false) } label: {
                        Label("Zoom out", systemImage: "minus.magnifyingglass")
                    }
                    .disabled(zoomMode == .digital && scale <= 1)
                    .accessibilityIdentifier("live.zoomOut")
                    if zoomMode == .digital {
                        Text("\(Int(scale * 100))%").monospacedDigit()
                        Button("Reset zoom") { resetZoom() }
                            .disabled(scale <= 1)
                            .accessibilityIdentifier("live.resetZoom")
                    }
                    Button { changeZoom(inward: true) } label: {
                        Label("Zoom in", systemImage: "plus.magnifyingglass")
                    }
                    .disabled(zoomMode == .digital && scale >= 6)
                    .accessibilityIdentifier("live.zoomIn")
                }
                Spacer()
                Button {
                    isMuted.toggle()
                    applyAudio()
                } label: {
                    Label(isMuted ? "Unmute" : "Mute", systemImage: isMuted ? "speaker.slash.fill" : "speaker.wave.2.fill")
                }
                Button { NSApp.keyWindow?.toggleFullScreen(nil) } label: {
                    Label("Fullscreen", systemImage: "arrow.up.left.and.arrow.down.right")
                }
            }
        }
        .onAppear {
            active = true
            startPlayback()
        }
        .onChange(of: url) { _, _ in
            resetZoom()
            if active { startPlayback() }
        }
        .onChange(of: relayPort) { _, _ in if active { startPlayback() } }
        .onChange(of: zoomMode) { _, _ in resetZoom() }
        .onChange(of: rotation) { _, _ in resetZoom() }
        .onReceive(player.publisher(for: \.timeControlStatus)) { status in
            hlsPlaying = status == .playing
        }
        .onChange(of: nativeSession.hasVideo) { _, value in
            if value { considerNativePlayback() }
        }
        .onChange(of: nativeSession.hasIncomingAudio) { _, value in
            if value { considerNativePlayback() }
        }
        .onChange(of: nativeSession.failure) { _, failure in
            guard active, failure != nil else { return }
            cancelHandoff()
            if !usingHLS {
                usingHLS = true
                startHLS()
            }
        }
        .onDisappear {
            active = false
            stopPlayback()
        }
    }

    private func viewport(size: CGSize) -> some View {
        let zoom = zoomMode == .digital ? MacLivePolicy.scale(scale * pinch) : 1
        let offset = MacLivePolicy.offset(
            CGSize(width: pan.width + drag.width, height: pan.height + drag.height),
            zoom: zoom, size: size, rotation: rotation
        )
        return ZStack {
            Color.black
            Group {
                if usingHLS {
                    MacAVPlayerSurface(player: player, showsControls: false)
                } else {
                    NativeVideoSurface(track: nativeSession.videoTrack)
                }
            }
            .frame(width: size.width, height: size.height)
            .rotationEffect(.degrees(Double(rotation)))
            .scaleEffect(zoom * MacLivePolicy.fitScale(rotation: rotation, size: size))
            .offset(offset)
            .allowsHitTesting(false)

            if usingHLS && !hlsPlaying && !nativeSession.hasVideo {
                ProgressView("Opening live video…").tint(.white)
            }

            // Use a SwiftUI input surface over the native NSViews so mouse
            // drag and trackpad magnification never manipulate PTZ implicitly.
            if zoomMode == .digital {
                Rectangle().fill(.clear)
                    .contentShape(Rectangle())
                    .gesture(MagnificationGesture()
                        .updating($pinch) { value, state, _ in state = value }
                        .onEnded { value in
                            scale = MacLivePolicy.scale(scale * value)
                            pan = MacLivePolicy.offset(pan, zoom: scale, size: size, rotation: rotation)
                        })
                    .simultaneousGesture(DragGesture(minimumDistance: 4)
                        .updating($drag) { value, state, _ in
                            if scale * pinch > 1 { state = value.translation }
                        }
                        .onEnded { value in
                            pan = MacLivePolicy.offset(
                                CGSize(width: pan.width + value.translation.width,
                                       height: pan.height + value.translation.height),
                                zoom: scale, size: size, rotation: rotation
                            )
                        })
                    .onTapGesture(count: 2) { resetZoom() }
                    .accessibilityIdentifier("live.digitalViewport")
            }
        }
        .clipped()
    }

    private func changeZoom(inward: Bool) {
        switch zoomMode {
        case .digital:
            scale = MacLivePolicy.scale(scale * (inward ? 1.25 : 0.8))
            if scale == 1 { pan = .zero }
        case .hardware:
            onHardwareZoom(inward ? "zoom_in" : "zoom_out")
        case .none:
            break
        }
    }

    private func resetZoom() {
        scale = 1
        pan = .zero
    }

    private func startPlayback() {
        stopPlayback()
        usingHLS = true
        startHLS()
        nativeSession.start(hlsURL: url, isMuted: true, volume: 0.85, relayPort: relayPort)
    }

    private func startHLS() {
        stopHLS()
        hlsPlaying = false
        lastPlaybackTime = nil
        lastProgress = Date()
        let item = AVPlayerItem(url: url)
        item.preferredForwardBufferDuration = 0.25
        statusObservation = item.observe(\.status, options: [.new]) { item, _ in
            DispatchQueue.main.async {
                guard active, usingHLS, player.currentItem === item else { return }
                switch item.status {
                case .readyToPlay:
                    player.play()
                    onStatus("Live · HLS compatibility")
                    considerNativePlayback()
                case .failed:
                    scheduleHLSRetry()
                default:
                    break
                }
            }
        }
        stallObserver = NotificationCenter.default.addObserver(
            forName: .AVPlayerItemPlaybackStalled, object: item, queue: .main
        ) { _ in
            guard active, usingHLS, player.currentItem === item else { return }
            scheduleHLSRetry()
        }
        failureObserver = NotificationCenter.default.addObserver(
            forName: .AVPlayerItemFailedToPlayToEndTime, object: item, queue: .main
        ) { _ in
            guard active, usingHLS, player.currentItem === item else { return }
            scheduleHLSRetry()
        }
        player.automaticallyWaitsToMinimizeStalling = true
        player.replaceCurrentItem(with: item)
        applyAudio()
        onStatus("Opening live stream…")
        player.play()
        progressTimer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { _ in
            checkHLSProgress()
        }
    }

    private func checkHLSProgress() {
        guard active, usingHLS, let item = player.currentItem else { return }
        let seconds = player.currentTime().seconds
        if item.status == .readyToPlay, seconds.isFinite,
           lastPlaybackTime == nil || seconds > (lastPlaybackTime ?? 0) + 0.05 {
            lastPlaybackTime = seconds
            lastProgress = Date()
        } else if Date().timeIntervalSince(lastProgress) > 15 {
            scheduleHLSRetry()
        }
    }

    private func scheduleHLSRetry() {
        guard active, usingHLS, retryTask == nil else { return }
        onStatus("Live stream interrupted; reconnecting…")
        retryTask = Task { @MainActor in
            do { try await Task.sleep(for: .seconds(3)) } catch { return }
            guard active, usingHLS, !Task.isCancelled else { return }
            startHLS()
        }
    }

    private func considerNativePlayback() {
        guard active, usingHLS, nativeSession.hasVideo else { return }
        if nativeSession.hasIncomingAudio {
            useNativePlayback()
            return
        }
        guard handoffTask == nil else { return }
        handoffTask = Task { @MainActor in
            do { try await Task.sleep(for: .seconds(5)) } catch { return }
            if player.currentItem?.status == .unknown || player.currentItem == nil {
                do { try await Task.sleep(for: .seconds(5)) } catch { return }
            }
            handoffTask = nil
            guard active, usingHLS, nativeSession.hasVideo, !Task.isCancelled else { return }

            let hlsAudio: MacLivePolicy.HLSAudio
            if let item = player.currentItem, item.status == .readyToPlay {
                let tracks = item.tracks
                // Do not discard a working HLS stream if AVFoundation has
                // not identified its tracks yet.
                hlsAudio = tracks.isEmpty || tracks.contains { $0.assetTrack?.mediaType == .audio }
                    ? .present : .absent
            } else {
                hlsAudio = hlsPlaying ? .present : .unavailable
            }
            switch MacLivePolicy.handoff(
                nativeVideo: nativeSession.hasVideo,
                nativeAudio: nativeSession.hasIncomingAudio,
                hlsAudio: hlsAudio
            ) {
            case .useWebRTC:
                useNativePlayback()
            case .keepHLS:
                nativeSession.stop()
                onStatus("Live · HLS compatibility")
            case .wait:
                break
            }
        }
    }

    private func useNativePlayback() {
        cancelHandoff()
        usingHLS = false
        stopHLS()
        applyAudio()
        onStatus("Live · WebRTC")
    }

    private func applyAudio() {
        player.isMuted = isMuted
        nativeSession.setAudio(isMuted: usingHLS || isMuted, volume: 0.85)
    }

    private func cancelHandoff() {
        handoffTask?.cancel()
        handoffTask = nil
    }

    private func stopHLS() {
        retryTask?.cancel()
        retryTask = nil
        statusObservation?.invalidate()
        statusObservation = nil
        if let stallObserver {
            NotificationCenter.default.removeObserver(stallObserver)
            self.stallObserver = nil
        }
        if let failureObserver {
            NotificationCenter.default.removeObserver(failureObserver)
            self.failureObserver = nil
        }
        progressTimer?.invalidate()
        progressTimer = nil
        player.pause()
        player.replaceCurrentItem(with: nil)
        hlsPlaying = false
    }

    private func stopPlayback() {
        cancelHandoff()
        nativeSession.stop()
        stopHLS()
    }
}

struct MacAVPlayerSurface: NSViewRepresentable {
    let player: AVPlayer
    var showsControls = true

    func makeNSView(context: Context) -> AVPlayerView {
        let view = AVPlayerView()
        view.player = player
        view.controlsStyle = showsControls ? .floating : .none
        view.showsFullScreenToggleButton = showsControls
        return view
    }

    func updateNSView(_ view: AVPlayerView, context: Context) {
        view.player = player
        view.controlsStyle = showsControls ? .floating : .none
        view.showsFullScreenToggleButton = showsControls
    }

    static func dismantleNSView(_ view: AVPlayerView, coordinator: ()) {
        view.player = nil
    }
}
