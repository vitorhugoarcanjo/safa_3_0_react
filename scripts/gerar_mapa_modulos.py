# scripts/gerar_mapa_modulos.py
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_FEATURES = ROOT / "frontend" / "src" / "features"
BACKEND_DIR = ROOT / "backend"
DOCS_PRIVADO = ROOT / "docs" / "privado"
MODULES_DOCS_DIR = DOCS_PRIVADO / "modules"
OUTPUT_JSON = DOCS_PRIVADO / "architecture" / "module-map.json"

IMPORT_RE = re.compile(r"""(?:import\s+.*?\s+from\s+|import\s+)["']([^"']+)["']""")
API_URL_RE = re.compile(r"""["'`](/api/[a-zA-Z0-9_/\-${}]+)["'`]""")

# Captura @bp.route("/x", methods=["GET", "POST"]) e atalhos @bp.get("/x"), @bp.post("/x")...
FLASK_ROUTE_RE = re.compile(
    r"""@[\w_]+\.(?:route|get|post|put|delete|patch|options)\(\s*["']([^"']+)["']([^\n)]*)""",
    re.IGNORECASE,
)
METHODS_RE = re.compile(r"""methods\s*=\s*\[([^\]]+)\]""")
SHORT_METHOD_RE = re.compile(
    r"""@[\w_]+\.(get|post|put|delete|patch|options)\(""",
    re.IGNORECASE,
)
BLUEPRINT_PREFIX_RE = re.compile(
    r"""([\w_]+)\s*=\s*Blueprint\(\s*["'][^"']+["'][^)]*url_prefix\s*=\s*["']([^"']+)["']"""
)
REGISTER_PREFIX_RE = re.compile(
    r"""register_blueprint\(\s*([\w_]+)[^)]*url_prefix\s*=\s*["']([^"']+)["']"""
)
FLASK_PARAM_RE = re.compile(r"""<(?:[a-zA-Z0-9_]+:)?([a-zA-Z0-9_]+)>""")

SQL_TABLE_RE = re.compile(
    r"""\b(?:FROM|JOIN|INTO|UPDATE)\s+([a-zA-Z_][a-zA-Z0-9_\.]*)""",
    re.IGNORECASE,
)

SKIP_DIRS = {"__pycache__", "venv", ".venv", "env", "site-packages", "migrations", "tests"}


def read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _normalizar_rota(prefix: str, path: str) -> str:
    p = (prefix or "").strip()
    r = (path or "").strip()
    if not p:
        return r if r.startswith("/") else f"/{r}"
    return f"{p.rstrip('/')}/{r.lstrip('/')}"


def _rota_para_regex(route_path: str) -> re.Pattern[str]:
    escaped = re.escape(route_path)
    pattern = FLASK_PARAM_RE.sub(r"[^/]+", route_path)
    if pattern == route_path:
        return re.compile(rf"^{escaped}(?:/|$)")
    parts = re.split(r"<(?:[a-zA-Z0-9_]+:)?[a-zA-Z0-9_]+>", route_path)
    regex_str = "^" + "(?:[^/]+)".join(re.escape(part) for part in parts) + "(?:/|$)"
    return re.compile(regex_str)


def scan_backend_routes() -> list[dict]:
    routes: list[dict] = []
    if not BACKEND_DIR.exists():
        return routes

    # 1. Coleta prefixes declarados em Blueprints e register_blueprint
    bp_prefixes: dict[str, str] = {}
    py_files = [
        p
        for p in sorted(BACKEND_DIR.rglob("*.py"))
        if not (set(p.parts) & SKIP_DIRS)
    ]

    contents_by_file: list[tuple[Path, str]] = []
    for py_file in py_files:
        content = read_text_safe(py_file)
        contents_by_file.append((py_file, content))
        for bp_name, prefix in BLUEPRINT_PREFIX_RE.findall(content):
            bp_prefixes[bp_name] = prefix
        for bp_name, prefix in REGISTER_PREFIX_RE.findall(content):
            bp_prefixes.setdefault(bp_name, prefix)

    # 2. Extrai rotas
    for py_file, content in contents_by_file:
        rel = py_file.relative_to(ROOT).as_posix()
        tables = sorted(set(SQL_TABLE_RE.findall(content)))

        local_prefixes = dict(bp_prefixes)
        for bp_name, prefix in BLUEPRINT_PREFIX_RE.findall(content):
            local_prefixes[bp_name] = prefix

        for match in FLASK_ROUTE_RE.finditer(content):
            raw_route = match.group(1)
            tail = match.group(2) or ""
            decorator_line = content[max(0, match.start() - 40) : match.end()]

            # Tenta descobrir o prefixo do blueprint associado ao decorator
            bp_match = re.search(r"""@([\w_]+)\.""", decorator_line)
            prefix = local_prefixes.get(bp_match.group(1), "") if bp_match else ""
            full_route = _normalizar_rota(prefix, raw_route)

            short_match = SHORT_METHOD_RE.search(decorator_line)
            methods_match = METHODS_RE.search(tail)
            if short_match:
                methods = [short_match.group(1).upper()]
            elif methods_match:
                methods = [
                    m.strip().strip("\"'").upper()
                    for m in methods_match.group(1).split(",")
                    if m.strip()
                ]
            else:
                methods = ["GET"]

            routes.append(
                {
                    "route": full_route,
                    "methods": methods,
                    "file": rel,
                    "tables": tables[:20],
                }
            )

    return routes


def scan_module_doc(module_slug: str) -> dict:
    candidates = [
        MODULES_DOCS_DIR / module_slug / "MODULE.md",
        MODULES_DOCS_DIR / module_slug.replace("_", "-") / "MODULE.md",
        MODULES_DOCS_DIR / module_slug.replace("-", "_") / "MODULE.md",
    ]
    for path in candidates:
        if path.exists():
            return {
                "exists": True,
                "path": path.relative_to(ROOT).as_posix(),
                "content": read_text_safe(path),
            }
    return {"exists": False, "path": None, "content": ""}


def scan_frontend_features(backend_routes: list[dict]) -> list[dict]:
    modules: list[dict] = []
    if not FRONTEND_FEATURES.exists():
        return modules

    compiled_routes = [
        (r, _rota_para_regex(r["route"])) for r in backend_routes
    ]

    for feature_dir in sorted(p for p in FRONTEND_FEATURES.iterdir() if p.is_dir()):
        slug = feature_dir.name
        pages: list[str] = []
        hooks: list[str] = []
        apis: list[str] = []
        components: list[str] = []
        utils: list[str] = []
        cross_imports: set[str] = set()
        api_endpoints: set[str] = set()

        for file_path in sorted(feature_dir.rglob("*")):
            if not file_path.is_file() or file_path.suffix not in {".ts", ".tsx", ".css"}:
                continue

            rel = file_path.relative_to(ROOT).as_posix()
            name_lower = file_path.name.lower()

            if file_path.suffix in {".ts", ".tsx"}:
                content = read_text_safe(file_path)
                for imp in IMPORT_RE.findall(content):
                    if "features/" in imp:
                        cross_imports.add(imp)
                for ep in API_URL_RE.findall(content):
                    clean_ep = re.sub(r"\$\{[^}]+\}", "param", ep).rstrip("/") or "/"
                    api_endpoints.add(clean_ep)

            if "page.tsx" in name_lower:
                pages.append(rel)
            elif "hooks" in file_path.parts or file_path.name.startswith("use"):
                hooks.append(rel)
            elif name_lower == "api.ts" or "api" in file_path.parts:
                apis.append(rel)
            elif "components" in file_path.parts:
                components.append(rel)
            elif "utils" in file_path.parts:
                utils.append(rel)

        linked_backend: list[dict] = []
        seen_keys: set[tuple[str, str]] = set()
        for r, regex in compiled_routes:
            matched = any(
                regex.match(ep)
                or ep.startswith(r["route"].rstrip("/"))
                or r["route"].rstrip("/").startswith(ep)
                for ep in api_endpoints
            )
            if matched:
                key = (r["file"], r["route"])
                if key not in seen_keys:
                    seen_keys.add(key)
                    linked_backend.append(r)

        modules.append(
            {
                "slug": slug,
                "path": feature_dir.relative_to(ROOT).as_posix(),
                "doc": scan_module_doc(slug),
                "pages": pages,
                "hooks": hooks,
                "apis": apis,
                "components": components,
                "utils": utils,
                "crossImports": sorted(cross_imports),
                "apiEndpoints": sorted(api_endpoints),
                "backendRoutes": linked_backend,
            }
        )

    return modules


def main() -> None:
    backend_routes = scan_backend_routes()
    modules = scan_frontend_features(backend_routes)

    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "totalModules": len(modules),
        "totalBackendRoutes": len(backend_routes),
        "modules": modules,
    }

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[OK] Mapa gerado em: {OUTPUT_JSON.relative_to(ROOT).as_posix()}")
    print(f"     Módulos: {len(modules)} | Rotas backend: {len(backend_routes)}")


if __name__ == "__main__":
    main()