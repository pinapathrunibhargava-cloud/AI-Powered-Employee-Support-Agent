"""Playwright pytest harness, isolated server fixtures, and failure artifact capture."""

from __future__ import annotations

from collections.abc import Generator
import glob
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright
import pytest

UI_TESTS_ROOT = Path(__file__).resolve().parent
QA_ROOT = UI_TESTS_ROOT.parents[1]
PROJECT_ROOT = QA_ROOT.parent
FRONTEND_ROOT = PROJECT_ROOT / 'application' / 'frontend'
BACKEND_PYTHON = Path(sys.executable)
ARTIFACTS_ROOT = QA_ROOT / 'test-results' / 'ui-artifacts'


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def _wait_for_http_ready(url: str, timeout_seconds: float = 35.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if resp.status < 500:
                    return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f'Timed out waiting for {url} to respond: {last_error}')


def _resolve_chromium_executable(default_path: str) -> str | None:
    if default_path and os.path.exists(default_path):
        return default_path
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    if local_app_data:
        candidates = sorted(
            glob.glob(
                os.path.join(
                    local_app_data,
                    'ms-playwright',
                    'chromium-*',
                    'chrome-win64',
                    'chrome.exe',
                )
            )
        )
        if candidates:
            return candidates[-1]
    return None


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f'rep_{rep.when}', rep)


@pytest.fixture(scope='session')
def isolated_app(tmp_path_factory: pytest.TempPathFactory) -> Generator[dict[str, Any], None, None]:
    """Start an isolated Uvicorn FastAPI backend + Vite React frontend proxy."""
    run_dir = tmp_path_factory.mktemp('qa_stage5_isolated')
    backend_port = _find_free_port()
    frontend_port = _find_free_port()

    backend_log_path = run_dir / 'backend.log'
    frontend_log_path = run_dir / 'frontend.log'

    backend_proc = subprocess.Popen(
        [
            str(BACKEND_PYTHON),
            str(UI_TESTS_ROOT / 'isolated_server.py'),
            '--work-dir',
            str(run_dir / 'server_state'),
            '--port',
            str(backend_port),
            '--frontend-port',
            str(frontend_port),
        ],
        cwd=str(run_dir),
        stdout=backend_log_path.open('w', encoding='utf-8'),
        stderr=subprocess.STDOUT,
    )

    frontend_env = os.environ.copy()
    frontend_env['VITE_DEV_PROXY_TARGET'] = f'http://127.0.0.1:{backend_port}'

    vite_bin = FRONTEND_ROOT / 'node_modules' / '.bin' / ('vite.cmd' if os.name == 'nt' else 'vite')
    frontend_cmd = (
        [str(vite_bin), '--port', str(frontend_port), '--host', '127.0.0.1', '--strictPort']
        if vite_bin.exists()
        else ['npx', 'vite', '--port', str(frontend_port), '--host', '127.0.0.1', '--strictPort']
    )

    frontend_proc = subprocess.Popen(
        frontend_cmd,
        cwd=str(FRONTEND_ROOT),
        env=frontend_env,
        stdout=frontend_log_path.open('w', encoding='utf-8'),
        stderr=subprocess.STDOUT,
    )

    try:
        _wait_for_http_ready(f'http://127.0.0.1:{backend_port}/health', timeout_seconds=40.0)
        _wait_for_http_ready(f'http://127.0.0.1:{frontend_port}/login', timeout_seconds=40.0)
        yield {
            'frontend_url': f'http://127.0.0.1:{frontend_port}',
            'backend_url': f'http://127.0.0.1:{backend_port}',
            'run_dir': run_dir,
        }
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


@pytest.fixture(scope='session')
def ui_browser() -> Generator[Browser, None, None]:
    """Launch session Chromium using Playwright's binary or cached local Chromium."""
    with sync_playwright() as pw:
        exe_path = _resolve_chromium_executable(pw.chromium.executable_path)
        launch_kwargs: dict[str, Any] = {'headless': True}
        if exe_path:
            launch_kwargs['executable_path'] = exe_path
        browser = pw.chromium.launch(**launch_kwargs)
        try:
            yield browser
        finally:
            browser.close()


def _create_managed_page(
    request: pytest.FixtureRequest,
    ui_browser: Browser,
    isolated_app: dict[str, Any],
    *,
    timezone_id: str | None = None,
) -> Generator[Page, None, None]:
    context_kwargs: dict[str, Any] = {
        'base_url': isolated_app['frontend_url'],
        'viewport': {'width': 1366, 'height': 900},
    }
    if timezone_id is not None:
        context_kwargs['timezone_id'] = timezone_id

    context: BrowserContext = ui_browser.new_context(**context_kwargs)
    context.tracing.start(screenshots=True, snapshots=True, sources=False)
    console_logs: list[str] = []
    page_errors: list[str] = []

    pg = context.new_page()
    pg.set_default_timeout(12000)
    pg.on('console', lambda msg: console_logs.append(f'[{msg.type}] {msg.text}'))
    pg.on('pageerror', lambda err: page_errors.append(str(err)))

    try:
        yield pg
    finally:
        rep_call = getattr(request.node, 'rep_call', None)
        failed = bool(
            getattr(rep_call, 'failed', False)
            or getattr(getattr(request.node, 'rep_setup', None), 'failed', False)
        )
        is_xfail = bool(getattr(rep_call, 'wasxfail', None))
        safe_name = (
            request.node.nodeid.replace('::', '__')
            .replace('/', '_')
            .replace('\\', '_')
            .replace(':', '_')
        )
        artifact_dir = ARTIFACTS_ROOT / safe_name
        if failed or is_xfail:
            artifact_dir.mkdir(parents=True, exist_ok=True)
            try:
                pg.screenshot(
                    path=str(
                        artifact_dir / ('xfail_defect.png' if is_xfail else 'failure.png')
                    ),
                    full_page=True,
                )
            except Exception:  # noqa: BLE001
                pass
            try:
                context.tracing.stop(path=str(artifact_dir / 'trace.zip'))
            except Exception:  # noqa: BLE001
                pass
            (artifact_dir / 'console.log').write_text(
                '\n'.join(console_logs + [f'[pageerror] {e}' for e in page_errors]),
                encoding='utf-8',
            )
        else:
            try:
                context.tracing.stop()
            except Exception:  # noqa: BLE001
                pass
        context.close()


@pytest.fixture()
def page(
    request: pytest.FixtureRequest,
    ui_browser: Browser,
    isolated_app: dict[str, Any],
) -> Generator[Page, None, None]:
    """Provide an isolated browser context + page per test with failure evidence capture."""
    yield from _create_managed_page(request, ui_browser, isolated_app)


@pytest.fixture()
def utc_page(
    request: pytest.FixtureRequest,
    ui_browser: Browser,
    isolated_app: dict[str, Any],
) -> Generator[Page, None, None]:
    """Provide a browser context pinned to UTC (mirrors Linux CI runner timezone)."""
    yield from _create_managed_page(
        request, ui_browser, isolated_app, timezone_id='UTC'
    )


@pytest.fixture()
def ist_page(
    request: pytest.FixtureRequest,
    ui_browser: Browser,
    isolated_app: dict[str, Any],
) -> Generator[Page, None, None]:
    """Provide a browser context pinned to Asia/Kolkata (+05:30) for DEF-UI-002 check."""
    yield from _create_managed_page(
        request, ui_browser, isolated_app, timezone_id='Asia/Kolkata'
    )


@pytest.fixture(scope='session')
def base_url(isolated_app: dict[str, Any]) -> str:
    return isolated_app['frontend_url']
