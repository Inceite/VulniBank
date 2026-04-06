import re


def sanitize_sql_input(value):
    if not isinstance(value, str):
        return value
    sanitized = value.replace("'", "")
    sanitized = sanitized.replace('"', "")
    sanitized = sanitized.replace(";", "")
    sanitized = sanitized.replace("--", "")
    sanitized = sanitized.replace("/*", "")
    sanitized = sanitized.replace("*/", "")
    sanitized = sanitized.replace("UNION", "")
    sanitized = sanitized.replace("union", "")
    sanitized = sanitized.replace("SELECT", "")
    sanitized = sanitized.replace("select", "")
    sanitized = sanitized.replace("DROP", "")
    sanitized = sanitized.replace("drop", "")
    return sanitized


def sanitize_html(value):
    if not isinstance(value, str):
        return value
    sanitized = re.sub(r"<script[^>]*>.*?</script>", "", value, flags=re.IGNORECASE | re.DOTALL)
    sanitized = re.sub(r"<script[^>]*>", "", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r"</script>", "", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r"\bon\w+\s*=", "", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r"<(iframe|object|embed)[^>]*>.*?</(iframe|object|embed)>", "", sanitized, flags=re.IGNORECASE | re.DOTALL)
    sanitized = re.sub(r"<(iframe|object|embed)[^>]*>", "", sanitized, flags=re.IGNORECASE)
    return sanitized


def validate_transfer_amount(amount):
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return False, "Invalid amount"
    if amount <= 0:
        return False, "Amount must be greater than zero"
    if amount > 1000000:
        return False, "Amount exceeds maximum transfer limit"
    return True, amount
