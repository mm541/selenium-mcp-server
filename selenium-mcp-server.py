import json
import logging
import time
from enum import Enum
from typing import Optional, Any, Literal
from dotenv import load_dotenv



# Third-party imports
try:
    from fastmcp import FastMCP
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.edge.options import Options as EdgeOptions
    from selenium.webdriver.firefox.options import Options as FirefoxOptions
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import (
        WebDriverException,
        NoSuchElementException,
        TimeoutException,
        StaleElementReferenceException,
        ElementNotInteractableException,
        NoAlertPresentException,
        InvalidSelectorException
    )
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError as e:
    raise ImportError(
        f"Missing required dependencies. Please install them using: pip install fastmcp selenium webdriver-manager. Error: {e}")

# ==========================================
# LOGGING CONFIGURATION
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("SeleniumMCP")


# ==========================================
# CONSTANTS AND ENUMS
# ==========================================
load_dotenv()
class SelectorStrategy(str, Enum):
    ID = "id"
    XPATH = "xpath"
    LINK_TEXT = "link text"
    PARTIAL_LINK_TEXT = "partial link text"
    NAME = "name"
    TAG_NAME = "tag name"
    CLASS_NAME = "class name"
    CSS_SELECTOR = "css selector"


class BrowserSelector(str, Enum):
    CHROME = "chrome"
    EDGE = "edge"
    FIREFOX = "firefox"


STRATEGY_MAP = {
    SelectorStrategy.ID: By.ID,
    SelectorStrategy.XPATH: By.XPATH,
    SelectorStrategy.LINK_TEXT: By.LINK_TEXT,
    SelectorStrategy.PARTIAL_LINK_TEXT: By.PARTIAL_LINK_TEXT,
    SelectorStrategy.NAME: By.NAME,
    SelectorStrategy.TAG_NAME: By.TAG_NAME,
    SelectorStrategy.CLASS_NAME: By.CLASS_NAME,
    SelectorStrategy.CSS_SELECTOR: By.CSS_SELECTOR,
}

DEFAULT_TIMEOUT = 10.0

logger.info("Selenium MCP Server Starting...")
# ==========================================
# BROWSER MANAGER CLASS
# ==========================================

class BrowserManager:
    """
    Singleton-like class to manage the Selenium WebDriver instance.
    Handles lifecycle, configuration, and thread-safe access.
    """

    def __init__(self, timeout:int = DEFAULT_TIMEOUT, browser_selector:BrowserSelector = BrowserSelector.FIREFOX):
        self.driver: Optional[webdriver.Remote] = None
        self.wait: Optional[WebDriverWait] = None
        self.current_highlight: Optional[Any] = None
        if browser_selector == BrowserSelector.FIREFOX:
            options = FirefoxOptions()
            options.add_argument("--headless")  # Run in headless mode
            options.add_argument("--no-sandbox")  # Bypass OS security model
            options.add_argument("--disable-dev-shm-usage")

            self.driver = webdriver.Firefox(options=options)
            self.wait = WebDriverWait(self.driver, timeout)

        elif browser_selector == BrowserSelector.CHROME:
            options = ChromeOptions()
            options.add_argument("--headless")  # Run in headless mode
            options.add_argument("--no-sandbox")  # Bypass OS security model
            options.add_argument("--disable-dev-shm-usage")

            self.driver = webdriver.Chrome(options=options)
            self.wait = WebDriverWait(self.driver, timeout)
        else:
            options = EdgeOptions()
            options.add_argument("--headless")  # Run in headless mode
            options.add_argument("--no-sandbox")  # Bypass OS security model
            options.add_argument("--disable-dev-shm-usage")

            self.driver = webdriver.Edge(options=options)
            self.wait = WebDriverWait(self.driver, timeout)




    def open(self, browser_selector:BrowserSelector = BrowserSelector.FIREFOX) -> str:
        if self.driver is not None:
            return "driver is already open"
        if browser_selector == BrowserSelector.FIREFOX:
            options = FirefoxOptions()
            options.add_argument("--headless")  # Run in headless mode
            options.add_argument("--no-sandbox")  # Bypass OS security model
            options.add_argument("--disable-dev-shm-usage")

            self.driver = webdriver.Firefox(options=options)


        elif browser_selector == BrowserSelector.CHROME:
            options = ChromeOptions()
            options.add_argument("--headless")  # Run in headless mode
            options.add_argument("--no-sandbox")  # Bypass OS security model
            options.add_argument("--disable-dev-shm-usage")

            self.driver = webdriver.Chrome(options=options)

        else:
            options = EdgeOptions()
            options.add_argument("--headless")  # Run in headless mode
            options.add_argument("--no-sandbox")  # Bypass OS security model
            options.add_argument("--disable-dev-shm-usage")

            self.driver = webdriver.Edge(options=options)

        return "driver opened successfully"

    def close(self) -> str:
        if self.driver:
            self.driver.quit()
            self.driver = None
            return "driver closed successfully"
        return "driver was already closed"

    def is_active(self) -> bool:
        """Checks if the driver is currently active and responsive."""
        if self.driver is None:
            return False
        try:
            _ = self.driver.current_url
            return True
        except Exception:
            return False

    def get_element(self, strategy: SelectorStrategy, value: str, timeout: float = DEFAULT_TIMEOUT):
        """
        Helper to find a single element with explicit wait.
        """
        if not self.is_active():
            raise RuntimeError("Browser is not active. Call open_browser first.")

        by_strategy = STRATEGY_MAP.get(strategy)
        if not by_strategy:
            raise ValueError(f"Invalid strategy: {strategy}")

        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_element_located((by_strategy, value)))

    def get_elements(self, strategy: SelectorStrategy, value: str, timeout: float = DEFAULT_TIMEOUT):
        """Helper to find multiple elements."""
        if not self.is_active():
            raise RuntimeError("Browser is not active.")

        by_strategy = STRATEGY_MAP.get(strategy)
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_all_elements_located((by_strategy, value)))


    def __del__(self):
        if self.driver:
            self.driver.quit()
            self.driver = None


# Global instance
browser_manager = BrowserManager()

# ==========================================
# FAST MCP SERVER SETUP
# ==========================================

mcp = FastMCP(
    "Selenium Automation Server"
)
# ==========================================
# MCP TOOLS - LIFECYCLE & NAVIGATION
# ==========================================


@mcp.tool()
def is_browser_active() -> bool:
    """Checks if the current browser is active."""
    return browser_manager.is_active()
@mcp.tool()
def open_browser(browser_selector:BrowserSelector = BrowserSelector.FIREFOX) -> str:
    """
    Opens a new browser instance.

    :param browser_selector:
    :return:
    """
    return browser_manager.open(browser_selector)

@mcp.tool()
def close_browser() -> str:
    """
    Closes the current browser instance and cleans up resources.

    :return:
    """
    return browser_manager.close()


@mcp.tool()
def goto_url(url: str) -> str:
    """
    Navigates the browser to the specified URL.

    Args:
        url: The full URL to navigate to (e.g., https://www.google.com).
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        browser_manager.driver.get(url)
        return f"Navigated to {url}. Page Body Content: {browser_manager.driver.title}"
    except WebDriverException as e:
        return f"Navigation failed: {str(e)}"


@mcp.tool()
def get_current_url() -> str:
    """Returns the URL of the current page."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    return browser_manager.driver.current_url


@mcp.tool()
def get_title() -> str:
    """Returns the title of the current page."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    return browser_manager.driver.title


@mcp.tool()
def refresh_page() -> str:
    """Refreshes the current page."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    browser_manager.driver.refresh()
    return "Page refreshed."


@mcp.tool()
def go_back() -> str:
    """Simulates the browser Back button."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    browser_manager.driver.back()
    return "Navigated back."


@mcp.tool()
def go_forward() -> str:
    """Simulates the browser Forward button."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    browser_manager.driver.forward()
    return "Navigated forward."


# ==========================================
# MCP TOOLS - ELEMENT INTERACTION
# ==========================================

@mcp.tool()
def click_element(
        strategy: Literal[
            "id", "xpath", "css selector", "name", "class name", "tag name", "link text"] = "css selector",
        selector: str = ""
) -> str:
    """
    Clicks an element identified by the strategy and selector.

    Args:
        strategy: How to locate the element (e.g., 'css selector', 'xpath', 'id').
        selector: The value to search for (e.g., '.submit-btn', '//div[@id="main"]').
    """
    global element
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector)
        # Try to scroll into view first to avoid overlay issues
        browser_manager.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                              element)
        time.sleep(0.5)  # Small delay for scroll to finish

        # Check interactability
        if element.is_enabled() and element.is_displayed():
            element.click()
            return f"Successfully clicked element: {selector} ({strategy})"
        else:
            return f"Element found but not interactable: {selector}"

    except TimeoutException:
        return f"Timeout: Element not found within {DEFAULT_TIMEOUT}s: {selector}"
    except ElementNotInteractableException:
        # Fallback to JS click
        try:
            browser_manager.driver.execute_script("arguments[0].click();", element)
            return f"Standard click failed, forced click via JS on: {selector}"
        except Exception as ex:
            return f"Force click failed: {str(e)}"
    except Exception as ex:
        return f"Error clicking element: {str(e)}"


@mcp.tool()
def type_text(
        text: str,
        strategy: Literal["id", "xpath", "css selector", "name"] = "css selector",
        selector: str = "",
        clear_first: bool = True,
        press_enter: bool = False
) -> str:
    """
    Types text into an input field.

    Args:
        text: The text to type.
        strategy: Locator strategy.
        selector: Locator value.
        clear_first: Whether to clear the field before typing.
        press_enter: Whether to press ENTER after typing.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector)

        if clear_first:
            element.clear()

        element.send_keys(text)

        if press_enter:
            element.send_keys(Keys.RETURN)
            return f"Typed '{text}' into {selector} and pressed ENTER."

        return f"Typed '{text}' into {selector}."
    except Exception as e:
        return f"Error typing text: {str(e)}"


@mcp.tool()
def get_element_text(
        strategy: Literal["id", "xpath", "css selector", "name", "tag name", "class name"] = "css selector",
        selector: str = ""
) -> str:
    """
    Gets the visible text of an element.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector)
        return element.text
    except Exception as e:
        return f"Error retrieving text: {str(e)}"


@mcp.tool()
def get_element_attribute(
        attribute: str,
        strategy: Literal["id", "xpath", "css selector"] = "css selector",
        selector: str = ""
) -> str:
    """
    Gets the value of a specific attribute (e.g., 'href', 'src', 'value') from an element.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector)
        val = element.get_attribute(attribute)
        return str(val) if val is not None else "Attribute not found/None"
    except Exception as e:
        return f"Error retrieving attribute: {str(e)}"


@mcp.tool()
def get_page_source() -> str:
    """
    Returns the full HTML source of the current page.
    WARNING: Can be very large.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    body_element = browser_manager.driver.find_element(By.TAG_NAME, "body")

    # Get the outer HTML of the body element
    body_html_content = body_element.get_attribute("outerHTML")

    return body_html_content


# ==========================================
# MCP TOOLS - INFORMATION EXTRACTION
# ==========================================

@mcp.tool()
def extract_table_data(
        strategy: Literal["id", "xpath", "css selector"] = "css selector",
        selector: str = "table"
) -> str:
    """
    Extracts data from an HTML table and returns it as a JSON string.
    Assumes standard <table>, <thead>/<th>, <tbody>/<tr>/<td> structure.
    """
    try:
        table = browser_manager.get_element(SelectorStrategy(strategy), selector)

        # Get headers
        headers = []
        header_elems = table.find_elements(By.TAG_NAME, "th")
        if not header_elems:
            # Try looking in the first tr if no th present
            first_row = table.find_element(By.TAG_NAME, "tr")
            header_elems = first_row.find_elements(By.TAG_NAME, "td")

        headers = [h.text.strip() for h in header_elems]

        # Get rows
        rows_data = []
        rows = table.find_elements(By.TAG_NAME, "tr")

        # Skip header row if we used it
        start_index = 1 if table.find_elements(By.TAG_NAME, "th") else 0

        for row in rows[start_index:]:
            cells = row.find_elements(By.TAG_NAME, "td")
            if not cells:
                continue  # Skip empty rows or header rows inside body

            row_dict = {}
            for i, cell in enumerate(cells):
                key = headers[i] if i < len(headers) else f"Column_{i}"
                row_dict[key] = cell.text.strip()
            rows_data.append(row_dict)

        return json.dumps(rows_data, indent=2)

    except Exception as e:
        return f"Error extracting table data: {str(e)}"


@mcp.tool()
def list_links() -> str:
    """
    Returns a list of all unique links (href + text) on the current page.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        elements = browser_manager.driver.find_elements(By.TAG_NAME, "a")
        links = []
        seen_urls = set()

        for el in elements:
            href = el.get_attribute("href")
            if href and href not in seen_urls:
                text = el.text.strip() or "[Image/No Text]"
                links.append({"text": text, "url": href})
                seen_urls.add(href)

        return json.dumps(links[:100], indent=2) + (f"\n... (Total {len(links)} links)" if len(links) > 100 else "")
    except Exception as e:
        return f"Error listing links: {str(e)}"


# ==========================================
# MCP TOOLS - SCREENSHOTS & VISUALS
# ==========================================

@mcp.tool()
def take_screenshot(filename: Optional[str] = None) -> str:
    """
    Takes a screenshot of the current viewport.

    Args:
        filename: Optional. If provided, saves to disk. If None, returns base64 string.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        if filename:
            browser_manager.driver.save_screenshot(filename)
            return f"Screenshot saved to {filename}"
        else:
            png_data = browser_manager.driver.get_screenshot_as_base64()
            # We return a truncated message to avoid flooding the context,
            # but in a real app you might return the full base64 or an image resource.
            return f"Screenshot taken (Base64 length: {len(png_data)}). Start: {png_data[:30]}..."
    except Exception as e:
        return f"Error taking screenshot: {str(e)}"


@mcp.tool()
def save_full_page_screenshot(filename: str = "full_page.png") -> str:
    """
    Attempts to take a full page screenshot by determining page height and resizing window (Headless only recommended).
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        # Get total height
        total_height = browser_manager.driver.execute_script("return document.body.scrollHeight")
        total_width = browser_manager.driver.execute_script("return document.body.scrollWidth")

        # Resize window
        browser_manager.driver.set_window_size(total_width, total_height)
        time.sleep(1)  # Wait for render

        browser_manager.driver.save_screenshot(filename)
        return f"Full page screenshot saved to {filename} ({total_width}x{total_height})"
    except Exception as e:
        return f"Error taking full page screenshot: {str(e)}"


# ==========================================
# MCP TOOLS - ADVANCED ACTIONS
# ==========================================

@mcp.tool()
def execute_javascript(script: str) -> str:
    """
    Executes custom JavaScript on the current page.

    Args:
        script: The JavaScript code to run. Return values are captured.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        result = browser_manager.driver.execute_script(script)
        return f"Script executed. Result: {str(result)}"
    except Exception as e:
        return f"Javascript error: {str(e)}"


@mcp.tool()
def scroll_to(x: int, y: int) -> str:
    """Scrolls the window to specific coordinates."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        browser_manager.driver.execute_script(f"window.scrollTo({x}, {y})")
        return f"Scrolled to ({x}, {y})"
    except Exception as e:
        return f"Scroll error: {str(e)}"


@mcp.tool()
def scroll_by(x: int, y: int) -> str:
    """Scrolls the window by a specific amount from current position."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        browser_manager.driver.execute_script(f"window.scrollBy({x}, {y})")
        return f"Scrolled by ({x}, {y})"
    except Exception as e:
        return f"Scroll error: {str(e)}"


@mcp.tool()
def hover_element(
        strategy: Literal["id", "xpath", "css selector"] = "css selector",
        selector: str = ""
) -> str:
    """
    Simulates hovering the mouse over an element.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector)
        actions = ActionChains(browser_manager.driver)
        actions.move_to_element(element).perform()
        return f"Hovered over {selector}"
    except Exception as e:
        return f"Hover error: {str(e)}"


@mcp.tool()
def drag_and_drop(
        source_selector: str,
        target_selector: str,
        strategy: Literal["id", "xpath", "css selector"] = "css selector"
) -> str:
    """
    Drags an element and drops it onto another.
    """
    try:
        source = browser_manager.get_element(SelectorStrategy(strategy), source_selector)
        target = browser_manager.get_element(SelectorStrategy(strategy), target_selector)

        actions = ActionChains(browser_manager.driver)
        actions.drag_and_drop(source, target).perform()
        return f"Dragged {source_selector} to {target_selector}"
    except Exception as e:
        return f"Drag and drop error: {str(e)}"


@mcp.tool()
def handle_alert(accept: bool = True, input_text: Optional[str] = None) -> str:
    """
    Handles a browser alert/prompt.

    Args:
        accept: True to accept (OK), False to dismiss (Cancel).
        input_text: Text to type into prompt before accepting.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        alert = browser_manager.driver.switch_to.alert
        text = alert.text

        if input_text:
            alert.send_keys(input_text)

        if accept:
            alert.accept()
            action_taken = "Accepted"
        else:
            alert.dismiss()
            action_taken = "Dismissed"

        return f"Alert handling successful. Text was: '{text}'. Action: {action_taken}."
    except NoAlertPresentException:
        return "No alert present."
    except Exception as e:
        return f"Alert error: {str(e)}"


@mcp.tool()
def switch_to_frame(
        selector: str,
        strategy: Literal["id", "name", "index"] = "name"
) -> str:
    """
    Switches context to an iframe.

    Args:
        selector: The name, id, or index (as string) of the frame.
        strategy: How to identify the frame.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        if strategy == "index":
            browser_manager.driver.switch_to.frame(int(selector))
        elif strategy == "id" or strategy == "name":
            # Usually frames can be switched to by finding the element first
            elem = browser_manager.driver.find_element(By.NAME if strategy == "name" else By.ID, selector)
            browser_manager.driver.switch_to.frame(elem)

        return f"Switched to frame: {selector}"
    except Exception as e:
        return f"Frame switch error: {str(e)}"


@mcp.tool()
def switch_to_default_content() -> str:
    """Returns context to the main document (exiting iframes)."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    browser_manager.driver.switch_to.default_content()
    return "Switched back to main content."


@mcp.tool()
def switch_tab(index: int) -> str:
    """
    Switches to a specific browser tab/window index (0-based).
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        handles = browser_manager.driver.window_handles
        if 0 <= index < len(handles):
            browser_manager.driver.switch_to.window(handles[index])
            return f"Switched to tab {index}. Title: {browser_manager.driver.title}"
        else:
            return f"Invalid tab index: {index}. Total tabs: {len(handles)}"
    except Exception as e:
        return f"Tab switch error: {str(e)}"


# ==========================================
# MCP TOOLS - COOKIES & STORAGE
# ==========================================

@mcp.tool()
def get_cookies() -> str:
    """Returns all cookies for the current domain as JSON."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    cookies = browser_manager.driver.get_cookies()
    return json.dumps(cookies, indent=2)


@mcp.tool()
def add_cookie(name: str, value: str, path: str = "/") -> str:
    """Adds a simple cookie to the current session."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        browser_manager.driver.add_cookie({"name": name, "value": value, "path": path})
        return f"Cookie {name} added."
    except Exception as e:
        return f"Error adding cookie: {str(e)}"


@mcp.tool()
def delete_all_cookies() -> str:
    """Deletes all cookies."""
    if not browser_manager.is_active():
        return "Error: Browser not open."
    browser_manager.driver.delete_all_cookies()
    return "All cookies deleted."


# ==========================================
# MCP TOOLS - WAIT & VALIDATION
# ==========================================

@mcp.tool()
def wait_for_element_visible(
        strategy: Literal["id", "xpath", "css selector", "name", "tag name", "class name"] = "css selector",
        selector: str = "",
        timeout: float = DEFAULT_TIMEOUT
) -> str:
    """
    Waits for a specified amount of time until an element is present and visible.

    Args:
        strategy: How to locate the element.
        selector: The value to search for.
        timeout: Maximum time to wait in seconds.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        by_strategy = STRATEGY_MAP[SelectorStrategy(strategy)]
        wait = WebDriverWait(browser_manager.driver, timeout)
        wait.until(EC.visibility_of_element_located((by_strategy, selector)))
        return f"Element {selector} is visible."
    except TimeoutException:
        return f"Timeout: Element {selector} was not visible within {timeout}s."
    except Exception as e:
        return f"Error waiting for visible element: {str(e)}"


@mcp.tool()
def wait_for_element_clickable(
        strategy: Literal["id", "xpath", "css selector", "name", "link text"] = "css selector",
        selector: str = "",
        timeout: float = DEFAULT_TIMEOUT
) -> str:
    """
    Waits for a specified amount of time until an element is visible and enabled to be clicked.

    Args:
        strategy: How to locate the element.
        selector: The value to search for.
        timeout: Maximum time to wait in seconds.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        by_strategy = STRATEGY_MAP[SelectorStrategy(strategy)]
        wait = WebDriverWait(browser_manager.driver, timeout)
        wait.until(EC.element_to_be_clickable((by_strategy, selector)))
        return f"Element {selector} is clickable."
    except TimeoutException:
        return f"Timeout: Element {selector} was not clickable within {timeout}s."
    except Exception as e:
        return f"Error waiting for clickable element: {str(e)}"


@mcp.tool()
def is_element_visible(
        strategy: Literal["id", "xpath", "css selector", "name", "tag name", "class name"] = "css selector",
        selector: str = ""
) -> str:
    """
    Checks if an element is currently visible. Returns 'True' or 'False'.
    This is a non-blocking check.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector, timeout=0.5)  # Short timeout
        return str(element.is_displayed())
    except (TimeoutException, NoSuchElementException):
        return "False"  # Not found, therefore not visible
    except Exception as e:
        return f"Error checking visibility: {str(e)}"


@mcp.tool()
def is_element_enabled(
        strategy: Literal["id", "xpath", "css selector", "name", "tag name", "class name"] = "css selector",
        selector: str = ""
) -> str:
    """
    Checks if an element is currently enabled. Returns 'True' or 'False'.
    This is a non-blocking check.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector, timeout=0.5)  # Short timeout
        return str(element.is_enabled())
    except (TimeoutException, NoSuchElementException):
        return "False"  # Not found, therefore not enabled
    except Exception as e:
        return f"Error checking enabled state: {str(e)}"








# ==========================================
# MCP TOOLS - ADVANCED INTERACTION
# ==========================================




@mcp.tool()
def click_shadow_dom_element(
        host_selector_css: str,
        element_selector_css: str
) -> str:
    """
    Clicks an element located inside a Shadow DOM.
    Uses CSS selectors for both the host and the internal element.

    Args:
        host_selector_css: CSS selector for the element HOSTING the shadow root.
        element_selector_css: CSS selector for the element INSIDE the shadow root to click.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        script = "return arguments[0].shadowRoot.querySelector(arguments[1])"
        host = browser_manager.get_element(SelectorStrategy.CSS_SELECTOR, host_selector_css)
        element_inside = browser_manager.driver.execute_script(script, host, element_selector_css)

        if element_inside:
            element_inside.click()
            return f"Clicked element '{element_selector_css}' inside shadow host '{host_selector_css}'."
        else:
            return f"Error: Element '{element_selector_css}' not found inside shadow host."
    except Exception as e:
        return f"Error clicking in shadow DOM: {str(e)}"


@mcp.tool()
def double_click_element(
        strategy: Literal["id", "xpath", "css selector", "name", "class name"] = "css selector",
        selector: str = ""
) -> str:
    """
    Performs a double-click on an element.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector)
        actions = ActionChains(browser_manager.driver)
        actions.double_click(element).perform()
        return f"Double-clicked element: {selector}"
    except Exception as e:
        return f"Error double-clicking: {str(e)}"


@mcp.tool()
def right_click_element(
        strategy: Literal["id", "xpath", "css selector", "name", "class name"] = "css selector",
        selector: str = ""
) -> str:
    """
    Performs a right-click (context click) on an element.
    """
    try:
        element = browser_manager.get_element(SelectorStrategy(strategy), selector)
        actions = ActionChains(browser_manager.driver)
        actions.context_click(element).perform()
        return f"Right-clicked element: {selector}"
    except Exception as e:
        return f"Error right-clicking: {str(e)}"


# ==========================================
# MCP TOOLS - WINDOW & TAB MANAGEMENT
# ==========================================

@mcp.tool()
def open_new_tab(url: str = "") -> str:
    """
    Opens a new browser tab and switches to it.

    Args:
        url: The URL to open in the new tab. If empty, opens a blank tab.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        browser_manager.driver.execute_script("window.open(arguments[0], '_blank');", url)
        # Switch to the new tab (it's always the last one)
        new_window = browser_manager.driver.window_handles[-1]
        browser_manager.driver.switch_to.window(new_window)
        return f"Opened new tab and switched to it. URL: {browser_manager.driver.current_url}"
    except Exception as e:
        return f"Error opening new tab: {str(e)}"


@mcp.tool()
def close_current_tab() -> str:
    """
    Closes the currently active browser tab and switches to the most recent tab.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."
    try:
        browser_manager.driver.close()
        # After closing, switch to the last available handle to avoid invalid state
        handles = browser_manager.driver.window_handles
        if handles:
            browser_manager.driver.switch_to.window(handles[-1])
            return "Tab closed. Switched to last active tab."
        else:
            # This was the last tab. The driver might be in an unstable state.
            # The browser_manager.is_active() will likely fail next.
            return "Last tab closed. Browser session may be ending."
    except Exception as e:
        return f"Error closing tab: {str(e)}"


@mcp.tool()
def list_all_tabs() -> str:
    """
    Returns a JSON list of all open tabs with their handles, titles, and URLs.
    """
    if not browser_manager.is_active():
        return "Error: Browser not open."

    try:
        current_handle = browser_manager.driver.current_window_handle
        handles = browser_manager.driver.window_handles
        tabs_info = []

        for handle in handles:
            browser_manager.driver.switch_to.window(handle)
            tabs_info.append({
                "handle": handle,
                "title": browser_manager.driver.title,
                "url": browser_manager.driver.current_url,
                "is_active": handle == current_handle
            })

        # Switch back to the original tab to not disrupt the user's context
        browser_manager.driver.switch_to.window(current_handle)

        return json.dumps(tabs_info, indent=2)
    except Exception as e:
        return f"Error listing tabs: {str(e)}"
# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    print("Selenium MCP Server Running...")
    print("Supported Tools:")

    logger.info("- open_browser, close_browser, goto_url, click_element, type_text, etc.")
    mcp.run()
