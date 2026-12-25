"""What spec.md promises about the input."""


def problem(data):
    """Why the spec does not allow this input, or None."""
    if type(data) is not dict or set(data) != {"text"}:
        return "the input does not have exactly the key text"
    text = data["text"]
    if type(text) is not str:
        return "text is not a string"
    if len(text) > 20_000:
        return "text has more than 20,000 characters"
    if any(char != "\n" and not " " <= char <= "~" for char in text):
        return "text has a character that is neither printable ASCII nor a line feed"
    if any(line.endswith("\\\\") for line in text.split("\n")):
        return "a line ends in two backslashes"
    return None
