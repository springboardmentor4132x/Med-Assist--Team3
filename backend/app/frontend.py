"""Serve React deep links alongside the API on a single deployment origin."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def mount_frontend(app: FastAPI, directory: Path) -> None:
    """Expose hashed assets and route browser pages to the built SPA document.

    The root build also copies public assets to Vercel's public/ CDN directory.
    This mount serves local requests and remains a runtime fallback. The HTML
    stays available to the function for React Router's direct page requests.
    API and asset errors must never turn into a successful HTML response.
    """
    app.mount("/assets", StaticFiles(directory=directory / "assets", check_dir=False), name="frontend-assets")

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def frontend_page(path: str):
        if path in {"api", "assets", "health"} or path.startswith(("api/", "assets/", "_vercel/", ".")):
            raise HTTPException(status_code=404, detail="Not found")
        if "." in path.rsplit("/", 1)[-1]:
            raise HTTPException(status_code=404, detail="Not found")
        index = directory / "index.html"
        if not index.is_file():
            raise HTTPException(status_code=503, detail="The frontend build is unavailable.")
        return FileResponse(index, headers={"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"})
