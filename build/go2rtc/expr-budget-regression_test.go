package main

import (
	"fmt"
	"runtime"
	"strings"
	"testing"

	"github.com/expr-lang/expr"
	"github.com/expr-lang/expr/vm"
)

// Keep the negative fixture bounded even when testing the previous dependency.
// The shared tree has 32768 leaves, not an unbounded allocation workload.
func TestPlainNVRExprBudget(t *testing.T) {
	for _, builtin := range []string{"toJSON", "string", "flatten"} {
		t.Run(builtin, func(t *testing.T) {
			var source strings.Builder
			source.WriteString("let a0 = [1, 1];")
			for i := 1; i <= 14; i++ {
				fmt.Fprintf(&source, "let a%d = [a%d, a%d];", i, i-1, i-1)
			}
			fmt.Fprintf(&source, "%s(a14)", builtin)
			program, err := expr.Compile(source.String())
			if err != nil { t.Fatal(err) }
			var before, after runtime.MemStats
			runtime.ReadMemStats(&before)
			_, err = (&vm.VM{MemoryBudget: 256}).Run(program, nil)
			runtime.ReadMemStats(&after)
			if err == nil || !strings.Contains(err.Error(), "memory budget exceeded") {
				t.Fatalf("expected bounded budget rejection, got %v", err)
			}
			if allocated := after.TotalAlloc - before.TotalAlloc; allocated > 256*1024 {
				t.Fatalf("budget checked after allocation: %d bytes", allocated)
			}
		})
	}
}

func TestPlainNVRExprNormalSource(t *testing.T) {
	result, err := expr.Eval(`"rtsp://" + host + "/live"`, map[string]any{"host": "camera.invalid"})
	if err != nil || result != "rtsp://camera.invalid/live" {
		t.Fatalf("ordinary expression changed: %v, %v", result, err)
	}
}
