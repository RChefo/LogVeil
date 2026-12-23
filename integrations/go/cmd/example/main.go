package main

import (
	"context"
	"fmt"
	lv "github.com/RChefo/LogVeil/integrations/go"
	"os"
)

func main() {
	r, err := lv.New(os.Getenv("LOGVEIL_BIN"), lv.Options{Profile: "strict"})
	if err != nil {
		fmt.Fprintln(os.Stderr, "LogVeil unavailable")
		os.Exit(1)
	}
	data, err := r.Redact(context.Background(), []byte("{\"token\":\"DEMO\",\"id\":1}"))
	closeErr := r.Close()
	if err != nil || closeErr != nil {
		fmt.Fprintln(os.Stderr, "Event dropped")
		os.Exit(1)
	}
	fmt.Println(string(data))
}
