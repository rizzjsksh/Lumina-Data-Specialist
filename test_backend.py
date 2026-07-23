import requests

print('=== Backend Health Test ===', flush=True)
try:
    r = requests.get('http://localhost:8000/health', timeout=5)
    print(f'GET /health -> {r.status_code}', flush=True)
    print(f'Response: {r.text[:200]}', flush=True)
except Exception as e:
    print(f'Error: {e}', flush=True)

print('\n=== Root Test ===', flush=True)
try:
    r = requests.get('http://localhost:8000/', timeout=5)
    print(f'GET / -> {r.status_code}', flush=True)
    print(f'Response: {r.text[:200]}', flush=True)
except Exception as e:
    print(f'Error: {e}', flush=True)

print('\n=== Docs Test ===', flush=True)
try:
    r = requests.get('http://localhost:8000/docs', timeout=5)
    print(f'GET /docs -> {r.status_code}', flush=True)
    print(f'Response length: {len(r.text)} chars', flush=True)
except Exception as e:
    print(f'Error: {e}', flush=True)

print('\n=== OpenAPI Test ===', flush=True)
try:
    r = requests.get('http://localhost:8000/openapi.json', timeout=5)
    print(f'GET /openapi.json -> {r.status_code}', flush=True)
    import json
    if r.status_code == 200:
        spec = r.json()
        paths = list(spec.get('paths', {}).keys())
        print(f'Available endpoints ({len(paths)} total):', flush=True)
        for p in paths:
            methods = list(spec['paths'][p].keys())
            print(f'  {p}: {methods}', flush=True)
except Exception as e:
    print(f'Error: {e}', flush=True)

print('\n=== CORS Test ===', flush=True)
try:
    r = requests.options(
        'http://localhost:8000/auth/login',
        headers={
            'Origin': 'http://localhost:3000',
            'Access-Control-Request-Method': 'POST',
            'Access-Control-Request-Headers': 'content-type',
        },
        timeout=5,
    )
    print(f'OPTIONS /auth/login -> {r.status_code}', flush=True)
    print(f'Access-Control-Allow-Origin: {r.headers.get("Access-Control-Allow-Origin")}', flush=True)
    print(f'Access-Control-Allow-Methods: {r.headers.get("Access-Control-Allow-Methods")}', flush=True)
    print(f'Access-Control-Allow-Credentials: {r.headers.get("Access-Control-Allow-Credentials")}', flush=True)
except Exception as e:
    print(f'Error: {e}', flush=True)
