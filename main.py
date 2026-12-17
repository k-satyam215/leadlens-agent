import argparse, json, os
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from crawl import crawl


def run():
    load_dotenv()
    cli = argparse.ArgumentParser()
    cli.add_argument(
        "domains", nargs="*", default=["postman.com", "supabase.com", "vapi.ai"]
    )
    cli.add_argument("--cache", type=Path)
    cli.add_argument("--collect", action="store_true")
    cli.add_argument("--out", type=Path, default=Path("output.json"))
    args = cli.parse_args()
    if args.collect and not args.cache:
        cli.error("--collect requires --cache")
    results = []
    with sync_playwright() as pw:
        browser = None
        for domain in args.domains:
            print("Company", domain, flush=True)
            item = dict(domain=domain, status="failed", errors=[])
            context = None
            try:
                import re

                if not re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", domain):
                    raise ValueError("Expected bare domain")
                path = args.cache / (domain + ".json") if args.cache else None
                if path and path.exists() and not args.collect:
                    print("  Reading saved evidence")
                    pages, errors = json.loads(path.read_text("utf8"))
                else:
                    try:
                        if not browser:
                            browser = pw.chromium.launch(
                                channel=os.getenv("CHANNEL", "chrome"), headless=True
                            )
                        context = browser.new_context()
                        page = context.new_page()
                        page.route(
                            "**/*",
                            lambda r: (
                                r.abort()
                                if r.request.resource_type in ("image", "media", "font")
                                else r.continue_()
                            ),
                        )
                    except Exception as e:
                        print("Static fallback", str(e)[:140])
                        item["errors"].append("Browser unavailable, static HTML only")
                        page = None
                    pages, errors = crawl(domain, page)
                    if path and pages:
                        path.parent.mkdir(exist_ok=True, parents=True)
                        path.write_text(json.dumps([pages, errors]), "utf8")
                item["errors"].extend(errors)
                print("  Pages:", len(pages), item["errors"], flush=True)
                if not pages:
                    raise ValueError("No usable evidence")
                if args.collect:
                    continue
                from extract import enrich

                item.update(sources=[p["url"] for p in pages])
                item.update(enrich(domain, pages))
                item["status"] = "partial" if item["errors"] else "ok"
            except Exception as e:
                item["errors"].append(str(e)[:200])
            finally:
                if context:
                    try:
                        context.close()
                    except Exception:
                        item["errors"].append("Browser disconnected")
            if not args.collect:
                print(json.dumps(item, indent=2), flush=True)
                results.append(item)
                tmp = args.out.with_suffix(".tmp")
                tmp.write_text(json.dumps(results, indent=2), "utf8")
                tmp.replace(args.out)


if __name__ == "__main__":
    run()
