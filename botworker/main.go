package main

import (
	"context"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"

	"github.com/crucible/botworker/internal/dispatcher"
	"github.com/prometheus/client_golang/prometheus/promhttp"
	"github.com/redis/go-redis/v9"
)

func main() {
	redisURL := os.Getenv("REDIS_URL")
	if redisURL == "" {
		redisURL = "redis://localhost:6379"
	}

	opts, err := redis.ParseURL(redisURL)
	if err != nil {
		log.Fatalf("Failed to parse REDIS_URL: %v", err)
	}

	rdb := redis.NewClient(opts)

	// Check connection
	if err := rdb.Ping(context.Background()).Err(); err != nil {
		log.Fatalf("Failed to connect to Redis at %s: %v", redisURL, err)
	}

	log.Printf("Botworker started. Connected to Redis at %s", redisURL)

	// Expose simple HTTP server on :9090 for metrics
	go func() {
		http.Handle("/metrics", promhttp.Handler())
		log.Println("Starting metrics server on :9090")
		if err := http.ListenAndServe(":9090", nil); err != nil {
			log.Fatalf("Metrics server failed: %v", err)
		}
	}()

	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()

	d := dispatcher.NewDispatcher(rdb)

	log.Println("Waiting for benchmark jobs...")
	d.Run(ctx)

	log.Println("Botworker stopped.")
}
