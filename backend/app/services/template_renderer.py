"""Simple template renderer - replaces {variable} placeholders."""


def render_template(template_text: str, variables: dict) -> str:
    """Replace {key} placeholders in template_text with values from variables dict.

    Args:
        template_text: String with {variable_name} placeholders.
        variables: Dict mapping variable names to values.

    Returns:
        Rendered string with placeholders replaced.
    """
    if not template_text:
        return template_text

    result = template_text
    for key, value in variables.items():
        result = result.replace(f"{{{key}}}", str(value))
    return result
