# CVE-2025-25468: ticket 11415 technical disposition

Candidate: Docker 0.1.12 AMD64 manifest `sha256:a3fc8e98b67c191fda5a5bf27e981ee1eec1c7897ed69481debaf0bb81cefb4b`. Its archive and runtime binary have not been rebuilt or replaced.

The [original upstream report](https://ffmpeg.org/pipermail/ffmpeg-trac/2025-January/072373.html) identifies a 112-byte PacketListEntry allocated by ff_interleave_add_packet and retained on muxer error/close. The reporter subsequently withdrew the report and upstream closed it invalid. Those status labels alone were not used as proof of correction.

PlainNVR's supported video/audio recording path uses shared packet interleaving. Although the report's MPEG4 encoder is excluded from this compiled profile, H264/AAC recording also reaches the shared queue. Reachability is therefore confirmed, rather than excluded by the reproducer's encoder.

The independently documented [upstream correction c08d300](https://github.com/FFmpeg/FFmpeg/commit/c08d300481b8ebb846cd43a473988fdbc6793d1b), addressing ticket 11419, unconditionally frees the packet queue in avformat_free_context. This cleanup is present in the exact pinned FFmpeg 9.0.3 archive (SHA-256 ca9648b3add91f598ae8fecdddc18d8e58adc210efff22fd14a3ed39664aa7da). The CLI teardown reaches this cleanup; PlainNVR also waits for or kills/reaps its FFmpeg child on stopping recording. We are not asserting that tickets 11415 and 11419 are formally assigned aliases.

The existing cached FFmpeg build stage was inspected without rebuilding the release image. Its FFmpeg binary SHA-256 matches the frozen candidate: 3b84c1e6edba62b488747d07c7656e2fbba3edb0b22091e8986dfcf5924befc8. The exact static libavformat library SHA-256 is 2689ba2df69c46d4ef4413bf3d803f91bc689c508008ff29d9a47cffd62f1463.

A bounded regression harness queues 1, 4 and 16 instances of the reported 112-byte node and closes the output context before a trailer. The cached library frees 1, 4 and 16 nodes. A negative control built from the same source with only the c08 cleanup removed frees zero in each case; the harness subsequently frees those deliberately retained nodes. Sources, commands and raw results are retained beside this report.

The concrete reported allocation/close mechanism is corrected in shipped source. No product correction, candidate rebuild or residual-risk exception is indicated for that mechanism. The original poc33 attachment was not rerun. This is not proof of universal allocator safety and does not dispose of unrelated FFmpeg advisories.

The CNA's linked IAMF correction d5873be addresses a separate ticket and is separately present; The standalone IAMF muxer and demuxer are disabled in this profile. Standalone IAMF muxer/demuxer exclusions do not establish that MOV contains no internal IAMF parsing. That attribution inconsistency remains documented, but is not the basis of this fixed-mechanism conclusion. The previous uncertain-attribution decision request is superseded for this mechanism by this investigation. No owner risk acceptance has occurred. Protected review and provenance gates remain independent requirements.
