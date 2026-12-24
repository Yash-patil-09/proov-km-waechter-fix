# log_util.py
# A small logger: collect lines, print them, and flush them to a file.
import time

LOG_LINES: list[str] = []


def log(message: str) -> None:
    """Print a timestamped line and keep it for the next flush."""
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}"
    LOG_LINES.append(line)
    print(line)


def flush_log(path: str) -> None:
    """Append the collected lines to the file and clear them."""
    with open(path, "a", encoding="utf-8") as f:
        for line in LOG_LINES:
            f.write(line + "\n")
    LOG_LINES.clear()
