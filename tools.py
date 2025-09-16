import re
from urllib.parse import urlparse, parse_qs
from typing import Optional


def parseCookieFile(cookiefile):
    """
    Parse cookies from a file in Netscape format.

    Args:
        cookiefile (str): Path to the cookies file.

    Returns:
        dict: A dictionary containing cookies as key-value pairs.
    """

    cookies = {}
    with open(cookiefile, "r") as fp:
        for line in fp:
            if not line.startswith("#"):
                line_fields = line.strip().split("\t")
                # Make sure the line has at least 7 fields, as per Netscape format
                if len(line_fields) >= 7:
                    # Extract the cookie name and value
                    cookie_name = line_fields[5]
                    cookie_value = line_fields[6]
                    cookies[cookie_name] = cookie_value
    return cookies


def shortcode_from_url(url: str) -> Optional[str]:
    """
    Extracts the short code from a Terabox URL.

    Supports formats like:
    - https://www.terabox.com/s/1I0885xwwDvdD0H0YeBJtPw
    - https://www.terabox.com/share/init?surl=abc123

    Parameters:
        url (str): The URL to extract the code from.

    Returns:
        str or None: The extracted code, or None if not found.
    """
    parsed_url = urlparse(url)

    # Try to extract from path: /s/<code>
    match = re.search(r"/s/([a-zA-Z0-9_-]+)", parsed_url.path)
    if match:
        return match.group(1)

    # Try to extract from query: ?surl=<code>
    query_params = parse_qs(parsed_url.query)
    if "surl" in query_params:
        return query_params["surl"][0]

    return None


def fmt_size(size_bytes: int | str) -> str:
    size_bytes = int(size_bytes)
    """
    Returns a human-readable file size from the given number of bytes.

    Parameters:
        size_bytes (int): The number of bytes to be converted to a file size.

    Returns:
        str: The file size in a human-readable format.
    """
    if size_bytes >= 1024 * 1024:
        size = size_bytes / (1024 * 1024)
        unit = "MB"
    elif size_bytes >= 1024:
        size = size_bytes / 1024
        unit = "KB"
    else:
        size = size_bytes
        unit = "b"

    return f"{size:.2f} {unit}"


def get_urls_from_string(string: str) -> str | None:
    """
    Extracts all URLs from a given string.

    Parameters:
        string (str): The input string.

    Returns:
        str: The first URL found in the input string, or None if no URLs were found.
    """
    url_pattern = r"(?:https?://|www\.)(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
    urls = re.findall(url_pattern, string)
    return urls
