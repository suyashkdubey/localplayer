"""
Checks for avilable update in the application
"""

import urllib.request
import json
from importlib.metadata import version, PackageNotFoundError
from packaging.version import parse

PACKAGE_NAME = "localplayer"

def check_for_update() -> tuple[bool, str, str]:
    """Returns (is_update_available, current_version, latest_version)"""
    try:
        current_ver = version(PACKAGE_NAME)
    except PackageNotFoundError:
        return False, "0.0.0", "0.0.0"

    url = f"https://pypi.org{PACKAGE_NAME}/json"
    try:
        #Short timeout so that offline users dont get stuck waiting
        req = urllib.request.urlopen(url, timeout=2.5)
        data = json.loads(req.read().decode("UTF-8"))
        latest_ver = data["info"]["version"]

        if parse(latest_ver) > parse(current_ver):
            return True, current_ver, latest_ver

    except Exception:
        pass # Silently failing if user has no internet or pypi's server are down

    return False, current_ver, current_ver