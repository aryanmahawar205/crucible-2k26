package worker

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"math/rand"
	"net/http"
	"io"
	"os"
	"sync"
	"sync/atomic"
	"time"

	"github.com/HdrHistogram/hdrhistogram-go"
	"github.com/prometheus/client_golang/prometheus"
	"github.com/redis/go-redis/v9"
)

var (
	requestsSentTotal = prometheus.NewCounter(prometheus.CounterOpts{
		Name: "requests_sent_total",
		Help: "Total number of HTTP requests sent by the bot worker.",
	})
	activeWorkers = prometheus.NewGauge(prometheus.GaugeOpts{
		Name: "active_workers",
		Help: "Number of currently active worker pools.",
	})
	p99LatencyNs = prometheus.NewGauge(prometheus.GaugeOpts{
		Name: "p99_latency_ns",
		Help: "The 99th percentile latency of requests in nanoseconds.",
	})
)

func init() {
	prometheus.MustRegister(requestsSentTotal)
	prometheus.MustRegister(activeWorkers)
	prometheus.MustRegister(p99LatencyNs)
}

type BenchmarkJob struct {
	RunID        string
	SubmissionID string
	TargetHost   string
	TargetPort   string
	Concurrency  int
	DurationSec  int
	RPSTarget    int
}

type WorkerPool struct {
	job         BenchmarkJob
	redisClient *redis.Client
	histogram   *hdrhistogram.Histogram
	mu          sync.Mutex
	totalReqs   atomic.Int64
	errors      atomic.Int64
}

func NewWorkerPool(job BenchmarkJob, rdb *redis.Client) *WorkerPool {
	return &WorkerPool{
		job:         job,
		redisClient: rdb,
		histogram:   hdrhistogram.New(1, 10000000000, 3), // 1ns to 10s, 3 sig figs
	}
}

func (wp *WorkerPool) Run(ctx context.Context) {
	activeWorkers.Inc()
	defer activeWorkers.Dec()

	interval := time.Second / time.Duration(wp.job.RPSTarget)
	ticker := time.NewTicker(interval)
	defer ticker.Stop()

	sem := make(chan struct{}, wp.job.Concurrency)

	duration := time.Duration(wp.job.DurationSec) * time.Second
	deadlineCtx, cancel := context.WithTimeout(ctx, duration)
	defer cancel()

	client := &http.Client{
		Timeout: 5 * time.Second,
		Transport: &http.Transport{
			MaxIdleConns:        wp.job.Concurrency,
			MaxIdleConnsPerHost: wp.job.Concurrency,
			DisableKeepAlives:   false,
		},
	}

	go wp.emitStats(deadlineCtx)

dispatchLoop:
	for {
		select {
		case <-deadlineCtx.Done():
			break dispatchLoop
		case <-ticker.C:
			sem <- struct{}{}
			go func() {
				defer func() { <-sem }()
				wp.sendRequest(client)
			}()
		}
	}

	// Drain sem
	for i := 0; i < wp.job.Concurrency; i++ {
		sem <- struct{}{}
	}

	// Final metrics could be flushed here
	wp.flushFinalStats()
}

func (wp *WorkerPool) sendRequest(client *http.Client) {
	orderTypes := []string{"LIMIT", "MARKET", "CANCEL"}
	sides := []string{"BUY", "SELL"}
	payloadMap := map[string]interface{}{
		"type":  orderTypes[rand.Intn(len(orderTypes))],
		"side":  sides[rand.Intn(len(sides))],
		"price": 90.0 + rand.Float64()*20.0,
		"qty":   rand.Intn(100) + 1,
	}

	payloadBytes, _ := json.Marshal(payloadMap)
	url := fmt.Sprintf("http://%s:%s/order", wp.job.TargetHost, wp.job.TargetPort)

	req, _ := http.NewRequest("POST", url, bytes.NewReader(payloadBytes))
	req.Header.Set("Content-Type", "application/json")

	t0 := time.Now()
	resp, err := client.Do(req)
	t1 := time.Now()
	latencyNs := t1.Sub(t0).Nanoseconds()

	statusCode := 0
	if err == nil {
		statusCode = resp.StatusCode
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
	}

	isValid := (err == nil && statusCode == 200)

	wp.mu.Lock()
	wp.histogram.RecordValue(latencyNs)
	wp.mu.Unlock()

	wp.totalReqs.Add(1)
	requestsSentTotal.Inc()

	if !isValid {
		wp.errors.Add(1)
	}

	workerID, _ := os.Hostname()
	streamKey := fmt.Sprintf("metrics:%s", wp.job.RunID)

	wp.redisClient.XAdd(context.Background(), &redis.XAddArgs{
		Stream: streamKey,
		Values: map[string]interface{}{
			"latency_ns": latencyNs,
			"http_status": statusCode,
			"worker_id":   workerID,
			"is_valid":    isValid,
			"ts":          t0.UnixNano(),
		},
	})
}

func (wp *WorkerPool) emitStats(ctx context.Context) {
	ticker := time.NewTicker(2 * time.Second)
	defer ticker.Stop()

	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			wp.mu.Lock()
			p50 := wp.histogram.ValueAtQuantile(50)
			p99 := wp.histogram.ValueAtQuantile(99)
			wp.mu.Unlock()

			p99LatencyNs.Set(float64(p99))

			total := wp.totalReqs.Load()
			hashKey := fmt.Sprintf("run:%s", wp.job.RunID)

			wp.redisClient.HSet(context.Background(), hashKey, map[string]interface{}{
				"requests_sent": total,
				"current_p50":   p50,
				"current_p99":   p99,
			})
		}
	}
}

func (wp *WorkerPool) flushFinalStats() {
	wp.mu.Lock()
	p50 := wp.histogram.ValueAtQuantile(50)
	p99 := wp.histogram.ValueAtQuantile(99)
	wp.mu.Unlock()

	total := wp.totalReqs.Load()
	hashKey := fmt.Sprintf("run:%s", wp.job.RunID)

	wp.redisClient.HSet(context.Background(), hashKey, map[string]interface{}{
		"requests_sent": total,
		"current_p50":   p50,
		"current_p99":   p99,
	})
}
