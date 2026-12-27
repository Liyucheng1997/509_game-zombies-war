#!/bin/bash
# restarts this project's dev server on port 5509 (vite lists public files only at start)
cd "$(dirname "$0")/.."; P=$(netstat -ano | grep ":5509 " | grep LISTENING | awk '{print $5}' | head -1); [ -n "$P" ] && taskkill //PID $P //F > /dev/null; (npx vite > Saved/vite.log 2>&1 &); for i in 1 2 3 4 5 6 7 8; do sleep 1; curl -s -o /dev/null http://localhost:5509/ && break; done; echo served
