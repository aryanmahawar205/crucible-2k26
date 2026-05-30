FROM golang:1.22 AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download || true
COPY . .
RUN go build -o botworker main.go

FROM debian:bookworm-slim
WORKDIR /app
COPY --from=builder /app/botworker .
CMD ["./botworker"]
