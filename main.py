#!/usr/bin/env python3

import argparse
import os
import sys

from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import unquote

EADDRINUSE = 98
EADDRNOTAVAIL = 99

class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Strip query parameters before processing
        path = path.split('?', 1)[0]
        path = unquote(path)

        if path.endswith(".html"):
            new = path[:-5]
            self.send_response(301)
            self.send_header("Location", new)
            self.end_headers()
            return ""

        rel = path.lstrip("/")
        base = os.getcwd()

        p1 = os.path.join(base, rel)
        if os.path.isfile(p1):
            return p1

        p2 = os.path.join(base, rel, "index.html")
        if os.path.isfile(p2):
            return p2

        p3 = os.path.join(base, rel + ".html")
        if os.path.isfile(p3):
            return p3

        return p1

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument("directory", nargs='?', default=os.getcwd())
    args = parser.parse_args()

    # Change to target directory with error handling
    try:
        os.chdir(args.directory)
    except FileNotFoundError:
        print(f"cheese: directory '{args.directory}' does not exist.", file=sys.stderr)
        sys.exit(1)
    except PermissionError:
        print(f"cheese: permission denied accessing directory '{args.directory}'.", file=sys.stderr)
        sys.exit(1)

    # Create HTTP server, auto-incrementing port if already in use
    port = args.port
    while port < args.port + 100:
        try:
            httpd = HTTPServer((args.address, port), Handler)
            break
        except PermissionError:
            print(f"cheese: cannot bind to port {port}.", file=sys.stderr)
            if port < 1024:
                print("Ports below 1024 require root privileges.", file=sys.stderr)
                print(f"Try: sudo server --port={port}", file=sys.stderr)
                print("Or use a higher port: server --port=8080", file=sys.stderr)
            sys.exit(1)
        except OSError as e:
            if e.errno == EADDRINUSE:
                print(f"Port {port} is already in use, trying {port + 1}...", file=sys.stderr)
                port += 1
                if port >= args.port + 100:
                    print(f"cheese: no free port found in range {args.port}-{args.port + 99}.", file=sys.stderr)
                    sys.exit(1)
            elif e.errno == EADDRNOTAVAIL:
                print(f"cheese: cannot bind to address {args.address}:{port}.", file=sys.stderr)
                sys.exit(1)
            else:
                print(f"cheese: {e}", file=sys.stderr)
                sys.exit(1)

    print(f"Serving '{args.directory}' on \033[1mhttp://{args.address}:{port}/\033[0m")

    # Serve with graceful shutdown
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.shutdown()
        sys.exit(0)

if __name__ == "__main__":
    main()
