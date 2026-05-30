package main

import (
	"context"
	"log"
	"os"
	"os/signal"
	"syscall"

	"github.com/crucible/botworker/internal/dispatcher"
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

	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()

	d := dispatcher.NewDispatcher(rdb)

	log.Println("Waiting for benchmark jobs...")
	d.Run(ctx)

	log.Println("Botworker stopped.")
}
