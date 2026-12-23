package logveil

import (
	"bytes"
	"context"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

func binary(t testing.TB) string {
	t.Helper()
	p := os.Getenv("LOGVEIL_BIN")
	if p == "" {
		t.Fatal("set LOGVEIL_BIN to a trusted absolute CLI path")
	}
	return p
}
func TestSharedPipe(t *testing.T) {
	r, e := New(binary(t), Options{Fields: []string{"badge"}})
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	var wg sync.WaitGroup
	for i := 0; i < 150; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			v, err := r.Redact(context.Background(), []byte(fmt.Sprintf("{\"id\":%d,\"badge\":\"DEMO\",\"name\":\"مصر\"}", i)))
			if err != nil || string(v) != fmt.Sprintf("{\"id\":%d,\"badge\":\"[REDACTED]\",\"name\":\"مصر\"}", i) {
				t.Error("wrong response")
			}
		}(i)
	}
	wg.Wait()
	if r.Stats().Records != 150 {
		t.Fatal("counts")
	}
}
func TestFraming(t *testing.T) {
	r, e := New(binary(t), Options{})
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	ctx := context.Background()
	for _, v := range []string{"   ", "{}\n{}", "{}\r{}"} {
		if _, err := r.Redact(ctx, []byte(v)); err != ErrRejected {
			t.Fatal("bad frame")
		}
	}
	big := []byte("{\"data\":\"" + strings.Repeat("a", 80000) + "\"}")
	if v, e := r.Redact(ctx, big); e != nil || !bytes.Equal(v, big) {
		t.Fatal("long record")
	}
	if v, e := r.Redact(ctx, []byte("{\"DEMO\":")); v != nil || e != ErrRejected {
		t.Fatal("unsafe error")
	}
	if _, e := r.Redact(ctx, big); e != ErrClosed {
		t.Fatal("worker reused")
	}
}
func TestConfigurationAndCancellation(t *testing.T) {
	p := filepath.Join(t.TempDir(), "config.json")
	if err := os.WriteFile(p, []byte("{\"redaction\":{\"fields\":[\"badge\"]}}"), 0600); err != nil {
		t.Fatal("fixture")
	}
	r, e := New(binary(t), Options{Config: p, MaxBytes: 40, Timeout: 5 * time.Second})
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := r.Redact(ctx, []byte("{}")); e != ErrRejected {
		t.Fatal("expected cancellation")
	}
	if out, e := r.Redact(context.Background(), []byte("{\"badge\":\"DEMO\"}")); e != nil || string(out) != "{\"badge\":\"[REDACTED]\"}" {
		t.Fatal("policy")
	}
	if _, e := New("relative", Options{}); e != ErrSetup {
		t.Fatal("relative path")
	}
}
func TestRejectLossyArguments(t *testing.T) {
	for _, opts := range []Options{
		{Fields: []string{"badge\xff"}},
		{Config: filepath.Join(t.TempDir(), "bad\xff.json")},
	} {
		if client, err := New(binary(t), opts); err != ErrSetup || client != nil {
			t.Fatal("lossy process argument accepted")
		}
	}
}

func BenchmarkPipe(b *testing.B) {
	r, e := New(binary(b), Options{})
	if e != nil {
		b.Fatal(e)
	}
	defer r.Close()
	input := []byte("{\"token\":\"DEMO\"}")
	if _, e := r.Redact(context.Background(), input); e != nil {
		b.Fatal(e)
	}
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		v, e := r.Redact(context.Background(), input)
		if e != nil || string(v) != "{\"token\":\"[REDACTED]\"}" {
			b.Fatal("bad result")
		}
	}
}
