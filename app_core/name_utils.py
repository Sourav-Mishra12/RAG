
import re

def to_collection_name(name: str) -> str:
    """
    Converts user input into safe collection name.
    """
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return f"{name}_documents"
