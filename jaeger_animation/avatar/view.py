"""A browser nobody sees, running the renderer page when no app window is.

    view = HiddenView(url).start()      # Chromium, headless, drawing on this machine's GPU
    view.alive                          # False once it has died and its one restart has failed
    view.close()

The page draws with WebGL, so this needs a GPU a headless browser can reach; `error` says why when it has none.
A host with its own window shows the page itself (PackBody.serve) and never starts this.
"""
import threading

GPU = ["--ignore-gpu-blocklist", "--enable-gpu", "--use-angle=metal" if __import__("sys").platform == "darwin" else "--use-angle=default"]
CHECK_S = 1.0


class HiddenView:
    def __init__(self, url, on_error=lambda text: None):
        self.url, self.on_error = url, on_error
        self.alive, self.error = False, ""
        self._stop, self._up = threading.Event(), threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True, name="hidden-view")   # Playwright's objects belong to the thread that made them

    def start(self, wait_s=20):
        self._thread.start()
        self._up.wait(wait_s)
        return self

    def close(self):
        self._stop.set()
        self._thread.join(timeout=10)

    def _run(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return self._fail("Drawing a live look with no window needs Playwright's Chromium (pip install playwright; playwright install chromium)")
        for attempt in (1, 2):                       # it is restarted once; a second death is reported, not retried forever
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True, args=GPU)
                    page = browser.new_page()
                    page.on("pageerror", lambda exc: self.on_error(str(exc)))
                    page.goto(self.url)
                    self.alive = True
                    self._up.set()
                    while not self._stop.is_set():
                        # Keep Playwright's synchronous dispatcher pumping.
                        # Event.wait would delay page-error callbacks until close.
                        page.wait_for_timeout(CHECK_S * 1000)
                        if not browser.is_connected() or page.is_closed():
                            raise RuntimeError("the hidden browser stopped")
                    browser.close()
                    return
            except Exception as exc:  # noqa: BLE001
                self.alive = False
                if attempt == 2 or self._stop.is_set():
                    return self._fail(f"The renderer's browser could not run: {exc}")
                self.on_error("The renderer's browser stopped and is being restarted")

    def _fail(self, text):
        self.alive, self.error = False, text
        self.on_error(text)
        self._up.set()
