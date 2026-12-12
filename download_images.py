import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

TARGET_DIR = "images"
WORKERS = 4


def download(name, url):
    path = os.path.join(TARGET_DIR, name)
    if os.path.exists(path):
        return name, "skipped"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                data = response.read()
            with open(path, "wb") as f:
                f.write(data)
            return name, "ok"
        except Exception as error:
            last_error = error
            time.sleep(2 * (attempt + 1))
    return name, f"failed: {last_error}"


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "images.json"
    with open(source, encoding="utf-8") as f:
        urls = json.load(f)
    os.makedirs(TARGET_DIR, exist_ok=True)

    results = {"ok": 0, "skipped": 0}
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, status in pool.map(lambda pair: download(*pair), urls.items()):
            if status in results:
                results[status] += 1
            else:
                print(f"{name}: {status}")
    print(f"downloaded {results['ok']}, already had {results['skipped']}, of {len(urls)}")


if __name__ == "__main__":
    main()
