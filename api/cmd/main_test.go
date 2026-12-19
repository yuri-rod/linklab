package main

import (
	"net/http"
	"net/http/httptest"
	"regexp"
	"strings"
	"testing"
)

func TestHealth(t *testing.T) {
	response := httptest.NewRecorder()
	handleHealth(response, httptest.NewRequest(http.MethodGet, "/health", nil))
	if response.Code != http.StatusOK || response.Body.String() != "ok" {
		t.Fatalf("health: %d %q", response.Code, response.Body.String())
	}
}

func TestShortenRejectsInvalidRequests(t *testing.T) {
	for _, tc := range []struct {
		name, method, body string
		want               int
	}{
		{"wrong method", http.MethodGet, "", http.StatusMethodNotAllowed},
		{"invalid JSON", http.MethodPost, "{", http.StatusBadRequest},
		{"empty target", http.MethodPost, `{"url":"  "}`, http.StatusBadRequest},
		{"relative path", http.MethodPost, `{"url":"/docs"}`, http.StatusBadRequest},
		{"missing host", http.MethodPost, `{"url":"https://:443"}`, http.StatusBadRequest},
		{"unsupported protocol", http.MethodPost, `{"url":"file:///tmp/example"}`, http.StatusBadRequest},
		{"multiple objects", http.MethodPost, `{"url":"https://example.org"}{}`, http.StatusBadRequest},
		{"oversized body", http.MethodPost, strings.Repeat(" ", 65537), http.StatusRequestEntityTooLarge},
	} {
		t.Run(tc.name, func(t *testing.T) {
			response := httptest.NewRecorder()
			handleShorten(response, httptest.NewRequest(tc.method, "/shorten", strings.NewReader(tc.body)))
			if response.Code != tc.want {
				t.Errorf("got %d, want %d", response.Code, tc.want)
			}
		})
	}
}

func TestGenerateCode(t *testing.T) {
	valid := regexp.MustCompile("^[abcdefghijkmnpqrstuvwxyz23456789]{6}$")
	for range 100 {
		if code := generateCode(6); !valid.MatchString(code) {
			t.Fatalf("invalid short code %q", code)
		}
	}
}
