// Continuous synthetic exchanges over one Go client. Arguments are seconds.
package main

import (
	"context"
	"fmt"
	lv "github.com/RChefo/LogVeil/integrations/go"
	"os"
	"sort"
	"strconv"
	"time"
)

func main() {
	seconds, err := strconv.Atoi(os.Args[1])
	if err != nil || seconds < 1 {
		panic("duration")
	}
	r, err := lv.New(os.Getenv("LOGVEIL_BIN"), lv.Options{})
	if err != nil {
		panic("setup")
	}
	defer r.Close()
	var payload [128][]byte
	var expected [128]string
	for i := range payload {
		payload[i] = []byte(fmt.Sprintf("{\"id\":%d,\"name\":\"القاهرة\",\"token\":\"DEMO\"}", i))
		expected[i] = fmt.Sprintf("{\"id\":%d,\"name\":\"القاهرة\",\"token\":\"[REDACTED]\"}", i)
	}
	start := time.Now()
	limit := time.Duration(seconds) * time.Second
	last := start
	var n uint64
	var samples []int64
	for {
		stamp := time.Now()
		for nBatch := 0; nBatch < 128; nBatch++ {
			i := n % 128
			value, err := r.Redact(context.Background(), payload[i])
			if err != nil || string(value) != expected[i] {
				panic("incorrect exchange")
			}
			n++
		}
		samples = append(samples, time.Since(stamp).Microseconds())
		if time.Since(last) >= 10*time.Second || time.Since(start) >= limit {
			counts := r.Stats()
			if counts.Records != n || counts.Failures != 0 {
				panic("incorrect statistics")
			}
			sort.Slice(samples, func(a, b int) bool { return samples[a] < samples[b] })
			size := len(samples)
			fmt.Printf("%d,%d,0,%d,%d,%d\n", time.Since(start).Milliseconds(), n, samples[size/2], samples[size*95/100], samples[size*99/100])
			samples = samples[:0]
			last = time.Now()
			if last.Sub(start) >= limit {
				break
			}
		}
	}
	if r.Close() != nil {
		panic("shutdown")
	}
}
