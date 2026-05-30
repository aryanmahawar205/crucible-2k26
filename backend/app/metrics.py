from prometheus_client import Counter, Histogram, Gauge

crucible_submissions_total = Counter(
    'crucible_submissions_total', 'Total submissions', ['status'])

crucible_benchmark_duration_seconds = Histogram(
    'crucible_benchmark_duration_seconds', 'Benchmark duration', ['status'],
    buckets=[10, 30, 60, 120, 300])

crucible_bot_requests_total = Counter(
    'crucible_bot_requests_total', 'Requests sent by bot fleet', ['run_id'])

crucible_ingester_buffer_size = Gauge(
    'crucible_ingester_buffer_size', 'Current ingester buffer size')

crucible_websocket_clients = Gauge(
    'crucible_websocket_clients', 'Active WebSocket connections')

crucible_container_boot_seconds = Histogram(
    'crucible_container_boot_seconds', 'Container provisioning time')

crucible_leaderboard_score = Gauge(
    'crucible_leaderboard_score', 'Current leaderboard scores', ['contestant'])
