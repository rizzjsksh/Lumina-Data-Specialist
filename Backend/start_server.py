import sys
import os

# Force flush stdout/stderr
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

print("Python startup...", flush=True)

try:
    import uvicorn
    print("uvicorn imported OK", flush=True)
except Exception as e:
    print(f"uvicorn import failed: {e}", flush=True)
    sys.exit(1)

print("After uvicorn import", flush=True)

try:
    from app.main import app
    print("app imported OK", flush=True)
except Exception as e:
    print(f"app import failed: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("After app import", flush=True)

print("Starting uvicorn...", flush=True)

try:
    config = uvicorn.Config(app, host='0.0.0.0', port=8000, log_level='debug')
    server = uvicorn.Server(config)
    import asyncio
    print("Before asyncio.run", flush=True)
    asyncio.run(server.serve())
    print("After asyncio.run", flush=True)
except Exception as e:
    print(f"Server error: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)