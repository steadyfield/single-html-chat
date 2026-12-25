#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local reverse proxy adding Access-Control-Allow-Origin: * for OpenAI-compatible services.

Browsers (especially pages opened via file://, whose origin is null) hit CORS
blocks when the API service returns no ACAO header. This script forwards
requests in between and adds the header, handling preflight OPTIONS too.
Streaming (SSE) is passed through chunk by chunk without buffering.

Usage:
    python cors_proxy.py [listen_port] [backend_url]
    Default: listen on 127.0.0.1:18800, forward to http://127.0.0.1:8000

After startup, set the Base URL in LLM Chat settings to:
    http://127.0.0.1:18800/v1

Zero dependencies (Python standard library only).
"""
import sys
# On ASCII-class locale hosts, printing non-ASCII would raise UnicodeEncodeError
# and kill the proxy; keep the locale encoding (GBK/UTF-8 terminals render
# correctly) and fall back to '?' for unencodable characters.
try:
    sys.stdout.reconfigure(errors='replace')
    sys.stderr.reconfigure(errors='replace')
except Exception:
    pass
import urllib.request
import urllib.error
from urllib.parse import urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LISTEN_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18800
BACKEND = (sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:8000').rstrip('/')
if '://' not in BACKEND:
    BACKEND = 'http://' + BACKEND
_bp = urlparse(BACKEND)
# Forward target is scheme://host:port only; the path part comes from the browser request
FWD_BASE = _bp.scheme + '://' + _bp.netloc
BASE_SUFFIX = _bp.path.rstrip('/')

# HTTP/1.0 + no Content-Length: the response body is bounded by connection close,
# so browser fetch can read it incrementally (streaming)
class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'

    def log_message(self, *a):
        pass

    def _cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.send_header('Content-Length', '0')
        self.end_headers()

    def _proxy(self, method):
        url = FWD_BASE + self.path
        length = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(length) if length else None
        req = urllib.request.Request(url, data=body, method=method)
        for k in ('Content-Type', 'Authorization', 'Accept'):
            v = self.headers.get(k)
            if v:
                req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                self.send_response(r.status)
                self._cors_headers()
                ct = r.headers.get('Content-Type')
                if ct:
                    self.send_header('Content-Type', ct)
                self.end_headers()
                while True:
                    chunk = r.read1(8192)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except urllib.error.HTTPError as e:
            data = e.read()
            self.send_response(e.code)
            self._cors_headers()
            ct = e.headers.get('Content-Type')
            if ct:
                self.send_header('Content-Type', ct)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:  # backend unreachable etc.
            data = ('{"error":{"message":"proxy error: %s"}}' % str(e)).encode()
            self.send_response(502)
            self._cors_headers()
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    def do_GET(self):
        self._proxy('GET')

    def do_POST(self):
        self._proxy('POST')


if __name__ == '__main__':
    print('proxy: http://127.0.0.1:%d  ->  %s' % (LISTEN_PORT, BACKEND), flush=True)
    print('html settings Base URL:  http://127.0.0.1:%d%s' % (LISTEN_PORT, BASE_SUFFIX), flush=True)
    ThreadingHTTPServer(('127.0.0.1', LISTEN_PORT), Handler).serve_forever()
