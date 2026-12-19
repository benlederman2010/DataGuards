"""נרמול נתיבי תיקיות לוגיים בכספת."""


def normalize_path(path):
    """
    מנרמל נתיב של תיקייה לוגית.
    """

    if not isinstance(path, str):
        raise TypeError("Path must be a string")

    path = path.strip()

    if not path:
        raise ValueError("Path cannot be empty")

    parts = [part for part in path.split("/") if part]

    if any(part in (".", "..") for part in parts):
        raise ValueError("Invalid folder path")

    if not parts:
        return "/"

    normalized_path = "/" + "/".join(parts) + "/"

    return normalized_path


if __name__ == "__main__":
    print(normalize_path("לימודים//פייתון"))
    print(normalize_path("/תמונות//חופשה/"))
    print(normalize_path("/"))

# Worksheet name, kept alongside the existing API.
normalize_folder_path = normalize_path
