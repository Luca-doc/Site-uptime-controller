-----BEGIN PGP SIGNED MESSAGE-----
Hash: SHA512

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class CheckResult:
    url: str
    status_code: int | None
    response_time_ms: float
    is_up: bool
    error: str | None = None
    checked_at: str = ""

    def __post_init__(self) -> None:
        if not self.checked_at:
            self.checked_at = datetime.now(timezone.utc).isoformat()


def check_website(url: str, timeout: int = 5) -> CheckResult:
    """Esegue una richiesta HTTP HEAD/GET e misura la latenza."""
    headers = {"User-Agent": "PythonUptimeMonitor/1.0"}
    req = Request(url, headers=headers)
    start_time = time.perf_counter()

    try:
        with urlopen(req, timeout=timeout) as response:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return CheckResult(
                url=url,
                status_code=response.status,
                response_time_ms=elapsed_ms,
                is_up=200 <= response.status < 400,
            )
    except HTTPError as e:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return CheckResult(
            url=url,
            status_code=e.code,
            response_time_ms=elapsed_ms,
            is_up=False,
            error=f"HTTP Error: {e.reason}",
        )
    except URLError as e:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return CheckResult(
            url=url,
            status_code=None,
            response_time_ms=elapsed_ms,
            is_up=False,
            error=f"Connection Error: {e.reason}",
        )


def run_monitor(urls: list[str], max_workers: int = 5) -> list[CheckResult]:
    results: list[CheckResult] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(check_website, url): url for url in urls}
        for future in as_completed(future_to_url):
            results.append(future.result())
    return results


if __name__ == "__main__":
    targets = [
        "https://python.org",
        "https://github.com",
        "https://wikipedia.org",
        "https://httpbin.org",
        "https://sito-inesistente-test-12345.it",
    ]

    print(f"Avvio controllo su {len(targets)} siti...\n")
    report = run_monitor(targets)

    for res in report:
        icon = "🟢" if res.is_up else "🔴"
        status = res.status_code if res.status_code else "DOWN"
        print(f"{icon} [{status}] {res.url} - {res.response_time_ms} ms")

    # Esporta il report in JSON
    with open("uptime_report.json", "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in report], f, indent=4, ensure_ascii=False)
    print("\nReport salvato in 'uptime_report.json'")

-----BEGIN PGP SIGNATURE-----

wrsEARYKAG0FgmsQgYoJEGk+RdxQv29tRRQAAAAAABwAIHNhbHRAbm90YXRp
b25zLm9wZW5wZ3Bqcy5vcmfuhKfEGXgyNjaCLHsDNuuVUuYFNu/6T+Bs8VCq
+pt8lRYhBKvM1XApJFO5swRoPGk+RdxQv29tAADzFQD/aip+1IFLs4k9s84e
4zN/FdGS8ozYDeQduw8SWw2RQesBANXMenpIEYMzKQRn2jpDDsvfxpM5eZD2
IDhH4vhA8aoP
=Bnor
-----END PGP SIGNATURE-----
