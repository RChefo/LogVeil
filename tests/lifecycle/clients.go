// Exercise failure paths using the trusted fixture worker, then a new real client.
package main

import (
	"context"
	lv "github.com/RChefo/LogVeil/integrations/go"
	"os"
	"time"
)

func require(b bool) {
	if !b {
		panic("lifecycle assertion failed")
	}
}
func main() {
	if len(os.Args) > 1 {
		client, e := lv.New(os.Getenv("LOGVEIL_BIN"), lv.Options{})
		require(e == nil)
		if os.Args[1] == "probe" {
			for i := 0; i < 2; i++ {
				clean, err := client.Redact(context.Background(), []byte(`{"token":"DEMO"}`))
				require(err == nil && string(clean) == `{"token":"[REDACTED]"}`)
			}
			require(client.Stats().Records == 2 && client.Close() == nil)
			return
		}
		defer func() { require(client.Close() == nil) }()
		_, e = os.Stdout.WriteString("ready\n")
		require(e == nil)
		time.Sleep(30 * time.Second)
		return
	}
	fake := os.Getenv("LOGVEIL_TEST_WORKER")
	raw := []byte("{\"token\":\"DEMO\"}")
	for _, mode := range []string{"startup", "badprobe", "gone", "exchange", "partial", "shutdown"} {
		start := time.Now()
		client, err := lv.New(fake, lv.Options{Timeout: 2 * time.Second, Fields: []string{mode}})
		if mode == "startup" || mode == "badprobe" {
			require(err == lv.ErrSetup && client == nil)
		} else {
			require(err == nil && client.Stats().Records == 0)
			if mode == "shutdown" {
				require(client.Close() == lv.ErrRejected)
			} else {
				out, e := client.Redact(context.Background(), raw)
				require(e == lv.ErrRejected && out == nil && client.Stats().Failures == 1)
			}
			out, e := client.Redact(context.Background(), raw)
			require(out == nil && e == lv.ErrClosed)
			require(client.Close() == nil)
		}
		require(time.Since(start) < 9*time.Second)
	}
	fresh, e := lv.New(os.Getenv("LOGVEIL_BIN"), lv.Options{})
	require(e == nil)
	out, e := fresh.Redact(context.Background(), raw)
	require(e == nil && string(out) == "{\"token\":\"[REDACTED]\"}" && fresh.Stats().Records == 1)
	require(fresh.Close() == nil && fresh.Close() == nil)
}
