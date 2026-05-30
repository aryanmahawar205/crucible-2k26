FROM golang:1.23-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download || true
COPY . .
RUN go build -o botworker main.go

FROM alpine:latest
WORKDIR /app
COPY --from=builder /app/botworker .
ENTRYPOINT ["/app/botworker"]
