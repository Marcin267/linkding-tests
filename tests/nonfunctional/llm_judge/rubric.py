RUBRIC_DIMENSIONS = [
    {
        "id": "visual_hierarchy",
        "name": "Visual Hierarchy & Layout",
        "iso_subcharacteristic": "Operability",
        "description": "Clarity of primary vs. secondary elements, spacing, alignment, and visual grouping.",
        "scale": {
            1: "Chaotic layout, overlapping elements, no clear focal point.",
            2: "Weak grouping, inconsistent spacing, primary actions hard to spot.",
            3: "Functional layout with acceptable spacing, minor alignment flaws.",
            4: "Clean grid, clear visual priority for main actions and content.",
            5: "Exemplary visual hierarchy, balanced whitespace, effortless scanning.",
        },
    },
    {
        "id": "readability_contrast",
        "name": "Typography, Readability & Contrast",
        "iso_subcharacteristic": "User interface aesthetics",
        "description": "Legibility of fonts, line lengths, text hierarchy, and foreground/background contrast.",
        "scale": {
            1: "Illegible text, severe contrast issues, cramped typography.",
            2: "Low contrast on secondary labels or dense blocks hard to read.",
            3: "Readable core content, minor contrast or font-size inconsistencies.",
            4: "Clear typographic scale and strong contrast across labels and content.",
            5: "Crisp typography, optimal line height, effortless reading across all elements.",
        },
    },
    {
        "id": "navigation_ia",
        "name": "Navigation & Information Architecture",
        "iso_subcharacteristic": "Appropriateness recognizability",
        "description": "Predictability of menus, active state indicators, and clarity of user location.",
        "scale": {
            1: "Missing or broken navigation, user cannot tell where they are.",
            2: "Ambiguous link labels, deep or confusing menu structure.",
            3: "Basic navigation works, some sections lack clear context.",
            4: "Clear top-level navigation, logical grouping, obvious current view.",
            5: "Self-explanatory navigation with clear landmarks and zero ambiguity.",
        },
    },
    {
        "id": "form_ergonomics",
        "name": "Form & Action Ergonomics",
        "iso_subcharacteristic": "User error protection",
        "description": "Clarity of input labels, helper hints, logical field order, and button affordances.",
        "scale": {
            1: "Unlabeled inputs, unclear submit actions, high risk of user error.",
            2: "Minimal guidance, ambiguous button states or poor field grouping.",
            3: "Usable forms with standard labels, limited inline hints.",
            4: "Well-labeled fields, helpful placeholder/hint text, clear primary CTA.",
            5: "Frictionless forms with proactive guidance, clear defaults, and safe actions.",
        },
    },
    {
        "id": "ui_consistency",
        "name": "UI Component Consistency",
        "iso_subcharacteristic": "Learnability",
        "description": "Uniform styling of buttons, inputs, links, icons, and feedback patterns across views.",
        "scale": {
            1: "Inconsistent controls that look and behave differently on every section.",
            2: "Noticeable mismatches in button styles, spacing, or terminology.",
            3: "Mostly consistent components with occasional styling drift.",
            4: "Cohesive design system with uniform buttons, inputs, and terminology.",
            5: "Strict component and terminology consistency across the entire view.",
        },
    },
    {
        "id": "semantic_accessibility",
        "name": "Semantic HTML & Accessibility",
        "iso_subcharacteristic": "Accessibility",
        "description": "Presence of semantic landmarks, form <label> associations, alt/aria attributes, and focus order.",
        "scale": {
            1: "Div-soup markup, inputs without labels or aria attributes.",
            2: "Major accessibility gaps (missing form labels, unlabeled icon buttons).",
            3: "Basic semantic structure, some icon buttons or regions lack ARIA labels.",
            4: "Proper landmarks (<header>, <main>, <nav>), associated labels, and ARIA hints.",
            5: "Rich semantic HTML, full label/ARIA coverage, screen-reader ready.",
        },
    },
]


def build_dimension_prompt(view_meta: dict, dimension: dict, html_excerpt: str) -> str:
    """Build a focused evaluation prompt for a single (view, dimension) pair."""
    scale_lines = "\n".join(f"  - {score}: {desc}" for score, desc in dimension["scale"].items())
    return f"""You are a senior QA & UX specialist evaluating a web application against ISO/IEC 25010 Usability standards.

Evaluate ONLY the single quality dimension below using BOTH the attached screenshot and the DOM HTML excerpt.

### Target View
- View ID: {view_meta["id"]}
- View Name: {view_meta["name"]}
- Route: {view_meta["route"]}
- User Context: {view_meta["context"]}

### Evaluation Dimension
- Dimension: {dimension["name"]} ({dimension["iso_subcharacteristic"]})
- Definition: {dimension["description"]}
- Scoring Rubric (1 to 5):
{scale_lines}

### Cleaned DOM HTML Excerpt
<dom_html>
{html_excerpt}
</dom_html>

### Output Requirements
Return ONLY a valid JSON object with exact keys:
- "score": integer from 1 to 5 matching the rubric above
- "evidence": concise observation (1-2 sentences) citing concrete UI or HTML elements from this view
- "improvement": one specific, actionable UX/UI improvement recommendation (1 sentence)
"""