import os
import sys
import urllib.request


def check(base_url):
    req = urllib.request.Request(base_url + "/v1/account")
    req.add_header("Authorization", "Bearer " + os.environ.get("API_KEY", ""))
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status


if __name__ == "__main__":
    print(check(sys.argv[1] if len(sys.argv) > 1 else "https://billing.example.com"))
