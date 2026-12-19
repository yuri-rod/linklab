# Multi-stage build for LinkLab API
FROM golang:1.27.5-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -o /linklab-api ./cmd

FROM alpine:3.25.1
RUN apk add --no-cache ca-certificates
COPY --from=builder /linklab-api /linklab-api
EXPOSE 8080
CMD ["/linklab-api"]
