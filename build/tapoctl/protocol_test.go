package main

import (
	"context"
	"crypto/sha256"
	"crypto/tls"
	"encoding/hex"
	"net"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestPinnedTLSCertificate(t *testing.T) {
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"ok":true}`))
	}))
	defer server.Close()
	sum := sha256.Sum256(server.Certificate().Raw)
	correct := hex.EncodeToString(sum[:])

	connect := func(pin string) (*cameraClient, error) {
		client, err := newCameraClient("127.0.0.1", "user", "password", pin, 3*time.Second)
		if err != nil {
			return nil, err
		}
		transport := client.http.Transport.(*http.Transport)
		transport.DialContext = func(ctx context.Context, network, _ string) (net.Conn, error) {
			return (&net.Dialer{}).DialContext(ctx, network, server.Listener.Addr().String())
		}
		return client, nil
	}
	client, err := connect(correct)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = client.post("/", map[string]any{"fixture": true}, nil); err != nil {
		t.Fatalf("matching pin was rejected: %v", err)
	}
	wrong, err := connect(strings.Repeat("0", 64))
	if err != nil {
		t.Fatal(err)
	}
	if _, err = wrong.post("/", map[string]any{"fixture": true}, nil); err == nil || !strings.Contains(err.Error(), "certificate") {
		t.Fatalf("mismatched pin was not rejected: %v", err)
	}
	if _, err = connect(""); err == nil {
		t.Fatal("missing certificate pin was accepted")
	}
}

func TestTLS10IsRejected(t *testing.T) {
	server := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(`{"ok":true}`))
	}))
	server.TLS = &tls.Config{MinVersion: tls.VersionTLS10, MaxVersion: tls.VersionTLS10}
	server.StartTLS()
	defer server.Close()
	sum := sha256.Sum256(server.Certificate().Raw)
	client, err := newCameraClient("127.0.0.1", "user", "password", hex.EncodeToString(sum[:]), 3*time.Second)
	if err != nil {
		t.Fatal(err)
	}
	transport := client.http.Transport.(*http.Transport)
	transport.DialContext = func(ctx context.Context, network, _ string) (net.Conn, error) {
		return (&net.Dialer{}).DialContext(ctx, network, server.Listener.Addr().String())
	}
	if _, err = client.post("/", map[string]any{"fixture": true}, nil); err == nil {
		t.Fatal("TLS 1.0 peer was accepted")
	}
}

func TestCameraRejectsRedirects(t *testing.T) {
	for _, code := range []int{301, 302, 303, 307, 308} {
		for _, location := range []string{"/next", "http://127.0.0.1/next", "https://other.invalid/next"} {
			t.Run(strconv.Itoa(code)+location, func(t *testing.T) {
				var connections atomic.Int32
				server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
					if r.URL.Path == "/" {
						w.Header().Set("Location", location)
						w.WriteHeader(code)
					}
				}))
				defer server.Close()
				sum := sha256.Sum256(server.Certificate().Raw)
				client, err := newCameraClient("127.0.0.1", "user", "password", hex.EncodeToString(sum[:]), 3*time.Second)
				if err != nil {
					t.Fatal(err)
				}
				client.http.Transport.(*http.Transport).DialContext = func(ctx context.Context, network, _ string) (net.Conn, error) {
					connections.Add(1)
					return (&net.Dialer{}).DialContext(ctx, network, server.Listener.Addr().String())
				}
				_, jsonErr := client.post("/", map[string]any{"fixture": true}, nil)
				_, rawErr := client.postRaw("/", "application/octet-stream", []byte("fixture"))
				for _, err := range []error{jsonErr, rawErr} {
					if err == nil || err.Error() != "camera returned HTTP "+strconv.Itoa(code) {
						t.Fatalf("expected original redirect rejection, got %v", err)
					}
				}
				if connections.Load() != 2 {
					t.Fatal("unexpected additional connection")
				}
			})
		}
	}
}
