"""Optional loopback web interface. Run with python main.py."""
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from inventory import LIMIT, ModelError, SourceError, analyze, page

app = FastAPI(title="Python Code Introspection", docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


@app.middleware("http")
async def local_only(request: Request, call_next):
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            return JSONResponse({"detail": "Use the local application."}, status_code=403)
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or len(length) > 9 or request.headers.get("transfer-encoding"):
            return JSONResponse({"detail": "A fixed request length is required."}, status_code=411)
        if int(length) > LIMIT + 8192:
            return JSONResponse({"detail": "Request too large."}, status_code=413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
        "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    )
    return response


@app.exception_handler(SourceError)
async def invalid_source(request: Request, exc: SourceError):
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.exception_handler(ModelError)
async def unavailable(request: Request, exc: ModelError):
    return JSONResponse({"detail": str(exc)}, status_code=503)


@app.get("/", response_class=HTMLResponse)
def home():
    sample = Path(__file__).with_name("sample.py").read_bytes()
    return page(analyze(sample), interactive=True)


def inspect_file(file: UploadFile, notes: bool) -> dict:
    if not (file.filename or "").lower().endswith(".py"):
        raise SourceError("Choose a Python (.py) file.")
    return analyze(file.file.read(LIMIT + 1), notes=notes)


@app.post("/inspect")
def inspect_source(file: UploadFile = File(...), notes: bool = False):
    return inspect_file(file, notes)


@app.post("/generate-readme")
def generate_readme(file: UploadFile = File(...), notes: bool = False):
    report = inspect_file(file, notes)
    return Response(report["markdown"], media_type="text/markdown",
                    headers={"Content-Disposition": 'attachment; filename="README.md"'})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)
