package dispatcher

import (
	"context"
	"fmt"
	"log"
	"os"
	"strconv"
	"time"

	"github.com/crucible/botworker/internal/worker"
	"github.com/redis/go-redis/v9"
)

type BenchmarkJob struct {
	RunID        string
	SubmissionID string
	TargetHost   string
	TargetPort   string
	Concurrency  int
	DurationSec  int
	RPSTarget    int
}

type Dispatcher struct {
	redisClient *redis.Client
}

func NewDispatcher(rdb *redis.Client) *Dispatcher {
	return &Dispatcher{
		redisClient: rdb,
	}
}

func (d *Dispatcher) Run(ctx context.Context) {
	hostname, _ := os.Hostname()
	pid := os.Getpid()
	consumerName := fmt.Sprintf("%s-%d", hostname, pid)
	groupName := "bot-workers"
	streamName := "benchmark-commands"

	// Ensure group exists
	err := d.redisClient.XGroupCreateMkStream(ctx, streamName, groupName, "$").Err()
	if err != nil && err.Error() != "BUSYGROUP Consumer Group name already exists" {
		log.Printf("Warning: Failed to create consumer group: %v", err)
	}

	for {
		select {
		case <-ctx.Done():
			log.Println("Dispatcher shutting down...")
			return
		default:
			// Block for messages
			args := &redis.XReadGroupArgs{
				Group:    groupName,
				Consumer: consumerName,
				Streams:  []string{streamName, ">"},
				Count:    1,
				Block:    5 * time.Second,
				NoAck:    false,
			}

			streams, err := d.redisClient.XReadGroup(ctx, args).Result()
			if err != nil {
				if err != redis.Nil { // redis.Nil means timeout, loop again
					log.Printf("Error reading from stream: %v", err)
					time.Sleep(1 * time.Second) // backoff
				}
				continue
			}

			for _, stream := range streams {
				for _, message := range stream.Messages {
					job, err := d.parseJob(message.Values)
					if err != nil {
						log.Printf("Failed to parse job %s: %v", message.ID, err)
					} else {
						log.Printf("Received job for run %s", job.RunID)
						go d.runBenchmark(ctx, job)
					}

					// Acknowledge the message
					d.redisClient.XAck(ctx, streamName, groupName, message.ID)
				}
			}
		}
	}
}

func (d *Dispatcher) parseJob(values map[string]interface{}) (BenchmarkJob, error) {
	job := BenchmarkJob{}

	if val, ok := values["run_id"].(string); ok {
		job.RunID = val
	}
	if val, ok := values["submission_id"].(string); ok {
		job.SubmissionID = val
	}
	if val, ok := values["target_host"].(string); ok {
		job.TargetHost = val
	}
	if val, ok := values["target_port"].(string); ok {
		job.TargetPort = val
	}
	if val, ok := values["concurrency"].(string); ok {
		if c, err := strconv.Atoi(val); err == nil {
			job.Concurrency = c
		}
	}
	if val, ok := values["duration_sec"].(string); ok {
		if ds, err := strconv.Atoi(val); err == nil {
			job.DurationSec = ds
		}
	}
	if val, ok := values["rps_target"].(string); ok {
		if rps, err := strconv.Atoi(val); err == nil {
			job.RPSTarget = rps
		}
	}

	return job, nil
}

func (d *Dispatcher) runBenchmark(ctx context.Context, job BenchmarkJob) {
	log.Printf("Starting benchmark for run %s", job.RunID)

	// Convert dispatcher.BenchmarkJob to worker.BenchmarkJob
	workerJob := worker.BenchmarkJob{
		RunID:        job.RunID,
		SubmissionID: job.SubmissionID,
		TargetHost:   job.TargetHost,
		TargetPort:   job.TargetPort,
		Concurrency:  job.Concurrency,
		DurationSec:  job.DurationSec,
		RPSTarget:    job.RPSTarget,
	}

	wp := worker.NewWorkerPool(workerJob, d.redisClient)
	wp.Run(ctx)

	log.Printf("Completed benchmark for run %s", job.RunID)
}
