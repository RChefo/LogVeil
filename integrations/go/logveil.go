// Package logveil runs a local Rust CLI over an ordered, long-lived NDJSON pipe.
package logveil

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"os/exec"
	"path/filepath"
	"sync"
	"time"
	"unicode/utf8"
)

var (
	ErrSetup    = errors.New("logveil: invalid setup or unavailable CLI")
	ErrRejected = errors.New("logveil: processing failed")
	ErrClosed   = errors.New("logveil: closed")
)

type Options struct {
	Config   string // Absolute trusted policy path. An empty profile respects this file.
	Profile  string
	Fields   []string
	MaxBytes int           // Maximum input bytes, default 1 MiB.
	Timeout  time.Duration // Startup and each admitted call, default 10 seconds.
}

type Stats struct{ Records, InputBytes, OutputBytes, Failures uint64 }

type Redactor struct {
	gate    chan struct{}
	cmd     *exec.Cmd
	input   io.WriteCloser
	output  *bufio.Reader
	limit   int
	timeout time.Duration
	closed  bool
	mu      sync.Mutex
	stats   Stats
}

// New waits for a validated, responsive CLI. No application payload is sent during startup.
func New(binary string, opts Options) (*Redactor, error) {
	if !utf8.ValidString(binary) || !utf8.ValidString(opts.Config) ||
		!filepath.IsAbs(binary) || opts.Config != "" && !filepath.IsAbs(opts.Config) {
		return nil, ErrSetup
	}
	if opts.MaxBytes == 0 {
		opts.MaxBytes = 1 << 20
	}
	if opts.Timeout == 0 {
		opts.Timeout = 10 * time.Second
	}
	if opts.MaxBytes < 1 || opts.MaxBytes > 16<<20 || opts.Timeout < 0 || len(opts.Fields) > 256 {
		return nil, ErrSetup
	}
	args := []string{"redact", "--format", "ndjson"}
	if opts.Config != "" {
		args = append(args, "--config", opts.Config)
	} else if opts.Profile == "" {
		opts.Profile = "strict"
	}
	switch opts.Profile {
	case "":
	case "strict", "standard", "custom":
		args = append(args, "--profile", opts.Profile)
	default:
		return nil, ErrSetup
	}
	for _, k := range opts.Fields {
		if k == "" || !utf8.ValidString(k) {
			return nil, ErrSetup
		}
		args = append(args, "--field", k)
	}
	cmd := exec.Command(binary, args...)
	in, err := cmd.StdinPipe()
	if err != nil {
		return nil, ErrSetup
	}
	out, err := cmd.StdoutPipe()
	if err != nil {
		in.Close()
		return nil, ErrSetup
	}
	// OS process creation itself is synchronous and may outlast the deadline.
	// Use an unbuffered handoff so that a late child always has an owner.
	ctx, cancel := context.WithTimeout(context.Background(), opts.Timeout)
	defer cancel()
	ready := make(chan *Redactor)
	go func() {
		var client *Redactor
		if cmd.Start() == nil {
			client = &Redactor{gate: make(chan struct{}, 1), cmd: cmd, input: in,
				output: bufio.NewReaderSize(out, 32768), limit: max(2, opts.MaxBytes), timeout: opts.Timeout}
			reply, err := client.Redact(ctx, []byte("{}"))
			if err != nil || !bytes.Equal(reply, []byte("{}")) {
				_ = client.stop(true)
				client = nil
			} else {
				client.limit = opts.MaxBytes
				client.stats = Stats{}
			}
		} else {
			_ = in.Close()
			_ = out.Close()
		}
		select {
		case ready <- client:
		case <-ctx.Done():
			if client != nil {
				_ = client.stop(true)
			}
		}
	}()
	select {
	case client := <-ready:
		if client == nil {
			return nil, ErrSetup
		}
		return client, nil
	case <-ctx.Done():
		return nil, ErrSetup
	}
}

func (r *Redactor) Stats() Stats { r.mu.Lock(); defer r.mu.Unlock(); return r.stats }

func (r *Redactor) stop(kill bool) error {
	if r.closed {
		return nil
	}
	r.closed = true
	if kill {
		_ = r.cmd.Process.Kill()
	}
	_ = r.input.Close()
	timer := time.AfterFunc(r.timeout, func() { _ = r.cmd.Process.Kill() })
	defer timer.Stop()
	if r.cmd.Wait() != nil {
		return ErrRejected
	}
	return nil
}

// Close waits for the active call, signals EOF and reaps the worker.
func (r *Redactor) Close() error {
	r.gate <- struct{}{}
	defer func() { <-r.gate }()
	return r.stop(false)
}

// Redact accepts exactly one compact JSON document without line breaks.
// Transport errors invalidate the worker to prevent response misalignment.
func (r *Redactor) Redact(ctx context.Context, raw []byte) (result []byte, err error) {
	select {
	case r.gate <- struct{}{}:
	case <-ctx.Done():
		return nil, ErrRejected
	}
	defer func() { <-r.gate }()
	if r.closed {
		return nil, ErrClosed
	}
	defer func() {
		r.mu.Lock()
		defer r.mu.Unlock()
		if err != nil {
			r.stats.Failures++
		} else {
			r.stats.Records++
			r.stats.InputBytes += uint64(len(raw))
			r.stats.OutputBytes += uint64(len(result))
		}
	}()
	if ctx.Err() != nil || len(raw) > r.limit || len(bytes.TrimSpace(raw)) == 0 || bytes.IndexAny(raw, "\r\n") >= 0 {
		return nil, ErrRejected
	}
	ctx, cancel := context.WithTimeout(ctx, r.timeout)
	defer cancel()
	abort := context.AfterFunc(ctx, func() { _ = r.cmd.Process.Kill() })
	defer abort()
	failed := func() ([]byte, error) { _ = r.stop(true); return nil, ErrRejected }
	line := make([]byte, len(raw)+1)
	copy(line, raw)
	line[len(raw)] = '\n'
	if n, e := r.input.Write(line); e != nil || n != len(line) {
		return failed()
	}
	for {
		part, e := r.output.ReadSlice('\n')
		if len(result)+len(part) > max(4096, r.limit*4)+1 {
			return failed()
		}
		result = append(result, part...)
		if e == nil {
			break
		}
		if e != bufio.ErrBufferFull {
			return failed()
		}
	}
	if !abort() || ctx.Err() != nil {
		return failed()
	}
	result = result[:len(result)-1]
	if !json.Valid(result) || len(result) == 0 || (result[0] != '{' && result[0] != '[') {
		return failed()
	}
	return result, nil
}
