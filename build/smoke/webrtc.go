package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"os"
	"time"

	"github.com/gorilla/websocket"
	"github.com/pion/webrtc/v4"
)

type signal struct {
	Type string `json:"type"`
	Value string `json:"value"`
}

func check(err error) {
	if err != nil {
		panic(err)
	}
}

func main() {
	if len(os.Args) != 4 {
		panic("usage: smoke-client websocket-url session-cookie origin")
	}
	u, err := url.Parse(os.Args[1])
	check(err)
	origin, err := url.Parse(os.Args[3])
	check(err)
	if u.Hostname() != "nvr" || origin.Host != u.Host || u.Scheme != "ws" {
		panic("fixture network only")
	}
	ws, _, err := websocket.DefaultDialer.Dial(os.Args[1], http.Header{
		"Cookie": {os.Args[2]}, "Origin": {os.Args[3]},
	})
	check(err)
	defer ws.Close()

	peer, err := webrtc.NewPeerConnection(webrtc.Configuration{})
	check(err)
	defer peer.Close()
	media := make(chan string, 2)
	peer.OnTrack(func(track *webrtc.TrackRemote, _ *webrtc.RTPReceiver) {
		for i := 0; i < 20; i++ {
			if _, _, err := track.ReadRTP(); err != nil {
				return
			}
		}
		media <- track.Codec().MimeType
	})
	for _, kind := range []webrtc.RTPCodecType{webrtc.RTPCodecTypeVideo, webrtc.RTPCodecTypeAudio} {
		_, err := peer.AddTransceiverFromKind(kind, webrtc.RTPTransceiverInit{Direction: webrtc.RTPTransceiverDirectionRecvonly})
		check(err)
	}
	desc, err := peer.CreateOffer(nil)
	check(err)
	gather := webrtc.GatheringCompletePromise(peer)
	check(peer.SetLocalDescription(desc))
	select {
	case <-gather:
	case <-time.After(5 * time.Second):
		panic("ICE gathering timed out")
	}
	check(ws.WriteJSON(signal{Type: "webrtc/offer", Value: peer.LocalDescription().SDP}))
	check(ws.SetReadDeadline(time.Now().Add(25 * time.Second)))
	var pending []string
	for peer.RemoteDescription() == nil {
		_, bytes, err := ws.ReadMessage()
		check(err)
		var message signal
		check(json.Unmarshal(bytes, &message))
		switch message.Type {
		case "webrtc/answer":
			check(peer.SetRemoteDescription(webrtc.SessionDescription{Type: webrtc.SDPTypeAnswer, SDP: message.Value}))
		case "webrtc/candidate":
			pending = append(pending, message.Value)
		case "error":
			panic(message.Value)
		}
	}
	for _, candidate := range pending {
		check(peer.AddICECandidate(webrtc.ICECandidateInit{Candidate: candidate}))
	}
	go func() {
		for {
			var message signal
			if ws.ReadJSON(&message) != nil {
				return
			}
			if message.Type == "webrtc/candidate" {
				_ = peer.AddICECandidate(webrtc.ICECandidateInit{Candidate: message.Value})
			}
		}
	}()
	want := map[string]bool{"video/H264": false, "audio/opus": false}
	timeout := time.After(20 * time.Second)
	for !want["video/H264"] || !want["audio/opus"] {
		select {
		case codec := <-media:
			want[codec] = true
			fmt.Printf("WebRTC accepted 20 normal RTP packets of %s\n", codec)
		case <-timeout:
			panic(fmt.Sprintf("WebRTC fixture media timed out (%s; %v)", peer.ConnectionState(), want))
		}
	}
}
