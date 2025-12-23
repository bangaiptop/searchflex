from __future__ import annotations

from flask import Flask, render_template, request
from dotenv import load_dotenv

from .config import Settings
from .es import create_client
from .search import SearchService


def create_app(settings: Settings | None = None) -> Flask:
    load_dotenv()
    settings = settings or Settings.from_env()

    app = Flask(
        __name__,
        template_folder="web/templates",
        static_folder="web/static",
    )
    app.config["SECRET_KEY"] = settings.flask_secret_key

    es = create_client(settings.elasticsearch_url)
    search_service = SearchService(
        es,
        index_alias=settings.elasticsearch_index_alias,
    )

    @app.get("/")
    def home():
        q = request.args.get("q", "")
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 10))

        result = search_service.search(q, page=page, per_page=per_page)

        # 🛡 Defensive: guarantee template variables
        result.setdefault("items", [])
        result.setdefault("total_hits", 0)
        result.setdefault("page", page)
        result.setdefault("per_page", per_page)
        result.setdefault("q", q)
        result.setdefault("error", None)

        return render_template("index.html", **result)

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    return app
