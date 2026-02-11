import re

def parse_views(views_text: str) -> int:
    """
    Parses Indonesian/YouTube view count strings into integers.
    Examples:
    - "1,2 jtx ditonton" -> 1200000
    - "123 rb ditonton" -> 123000
    - "534x ditonton" -> 534
    - "No views" -> 0
    """
    if not views_text:
        return 0
    
    # Normalize text: lowercase, remove " ditonton", " views"
    text = views_text.lower().replace(" ditonton", "").replace(" views", "").strip()
    
    if not text:
        return 0

    # Handle "jt" (million)
    if "jt" in text:
        # "1,2 jt" -> 1.2 * 1,000,000
        number_part = text.replace("jt", "").replace("x", "").strip().replace(",", ".")
        try:
            return int(float(number_part) * 1_000_000)
        except ValueError:
            return 0
            
    # Handle "rb" (thousand) - usually "rb" or "rb x"
    if "rb" in text:
        number_part = text.replace("rb", "").replace("x", "").strip().replace(",", ".")
        try:
            return int(float(number_part) * 1_000)
        except ValueError:
            return 0
            
    # Handle "M" (million standard)
    if "m" in text and "jam" not in text: # avoid "2 jam lug" confusion if any
        number_part = text.replace("m", "").strip().replace(",", ".")
        try:
            return int(float(number_part) * 1_000_000)
        except ValueError:
            pass # fallback

    # Handle "K" (thousand standard)
    if "k" in text:
        number_part = text.replace("k", "").strip().replace(",", ".")
        try:
            return int(float(number_part) * 1_000)
        except ValueError:
            pass

    # Handle plain numbers "534" or "2.304" (indonesian dot thousand separator sometimes)
    # But YouTube often uses space or nothing for small numbers.
    # Let's try to clear non-numeric except dot/comma
    
    # If no suffix, it might be raw number with separators.
    # e.g. "1.234" (one thousand) or "1,234" (US)
    # Indonesia uses dot for thousands usually: "1.234" = 1234
    
    clean_text = text.replace("x", "").strip()
    # Remove dots if they look like thousand separators (more than 3 digits total or followed by 3 digits)
    # Simple heuristic: remove all dots and commas if no decimal intent
    
    try:
        # try simple cleaning
        cleaned = re.sub(r'[^\d]', '', clean_text)
        return int(cleaned)
    except ValueError:
        return 0
