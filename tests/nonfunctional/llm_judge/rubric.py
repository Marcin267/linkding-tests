from pathlib import Path

PROMPT_TEMPLATE_PATH = Path(__file__).with_name("prompt.txt")

SCALE_ANCHORS = """- 1 (Critical): Severe usability or accessibility barriers; broken layout, missing labels, or unreadable text.
- 2 (Poor): Noticeable visual clutter, weak contrast, ambiguous navigation, or missing error prevention.
- 3 (Acceptable): Functional layout with minor contrast, active-state, or error-prevention gaps that hinder clarity.
- 4 (Good): Clean, consistent, and accessible interface following best practices with only minor polish opportunities.
- 5 (Excellent): Exemplary visual hierarchy, full WCAG AA/AAA compliance, clear feedback, and zero friction."""

RUBRIC_DIMENSIONS = [
    {
        "id": "visual_hierarchy",
        "name": "Visual Hierarchy & Layout",
        "iso_characteristic": "User interface aesthetics (ISO/IEC 25010 4.2.5)",
        "criteria": (
            "Evaluate spatial grouping, grid alignment, whitespace balance, card/panel separation, "
            "and visual prominence of primary actions over secondary elements."
        ),
    },
    {
        "id": "typography_contrast",
        "name": "Typography, Readability & Contrast",
        "iso_characteristic": "User interface aesthetics & Accessibility (ISO/IEC 25010 4.2.5 / 4.2.6)",
        "criteria": (
            "Evaluate heading hierarchy, font legibility, line spacing, helper-text readability, "
            "and foreground/background contrast ratios (WCAG 2.1 AA) across dark/light surfaces."
        ),
    },
    {
        "id": "navigation_ia",
        "name": "Navigation & Information Architecture",
        "iso_characteristic": "Appropriateness recognizability & Learnability (ISO/IEC 25010 4.2.1 / 4.2.2)",
        "criteria": (
            "Evaluate top-level menu clarity, logical grouping of links/dropdowns, active-page indicators, "
            "breadcrumbs, and user orientation within the application hierarchy."
        ),
    },
    {
        "id": "form_ergonomics",
        "name": "Form & Action Ergonomics",
        "iso_characteristic": "Operability & User error protection (ISO/IEC 25010 4.2.3 / 4.2.4)",
        "criteria": (
            "Evaluate input label clarity, required-field indicators, inline validation/help hints, "
            "autocomplete attributes, and confirmation safeguards for destructive actions."
        ),
    },
    {
        "id": "component_consistency",
        "name": "UI Component Consistency",
        "iso_characteristic": "Learnability & User interface aesthetics (ISO/IEC 25010 4.2.2 / 4.2.5)",
        "criteria": (
            "Evaluate uniformity of buttons, form inputs, icon toggles, spacing, and CSS class hygiene "
            "across repeated UI patterns."
        ),
    },
    {
        "id": "semantic_accessibility",
        "name": "Semantic HTML & Accessibility",
        "iso_characteristic": "Accessibility (ISO/IEC 25010 4.2.6)",
        "criteria": (
            "Evaluate proper use of semantic landmarks (<header>, <main>, <nav>, <section>), "
            "explicit <label for> bindings, aria-label/aria-describedby/aria-expanded attributes, and keyboard focusability."
        ),
    },
]


def load_prompt_template() -> str:
    if not PROMPT_TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Prompt template file not found: {PROMPT_TEMPLATE_PATH}")
    return PROMPT_TEMPLATE_PATH.read_text(encoding="utf-8")


def build_dimension_prompt(view: dict, dim: dict, html_excerpt: str) -> str:
    template = load_prompt_template()
    replacements = {
        "{view_name}": str(view["name"]),
        "{route}": str(view["route"]),
        "{dimension_name}": str(dim["name"]),
        "{iso_characteristic}": str(dim["iso_characteristic"]),
        "{criteria}": str(dim["criteria"]),
        "{scale_anchors}": SCALE_ANCHORS,
        "{html_excerpt}": html_excerpt,
    }
    prompt = template
    for placeholder, value in replacements.items():
        prompt = prompt.replace(placeholder, value)
    return prompt