import base64
import json
import os
import time
import re
from pathlib import Path
import requests
from tests.nonfunctional.llm_judge.rubric import RUBRIC_DIMENSIONS, build_dimension_prompt


MANIFEST_PATH = Path("reports/llm_artifacts/manifest.json")
RESULTS_JSON_PATH = Path("reports/llm_judge_results.json")
SUMMARY_MD_PATH = Path("reports/llm_judge_summary.md")


def _detect_provider() -> str:
    explicit = os.getenv("LLM_PROVIDER", "").strip().lower()
    if explicit:
        return explicit
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    raise RuntimeError(
        "No LLM provider configured. Set GEMINI_API_KEY, OPENAI_API_KEY, or LLM_PROVIDER=ollama."
    )


def _extract_json(raw_text: str) -> dict:
    """Parse JSON even if wrapped in markdown code fences."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.IGNORECASE)
    data = json.loads(cleaned)
    score = int(data["score"])
    if not 1 <= score <= 5:
        raise ValueError(f"Score out of range 1..5: {score}")
    return {
        "score": score,
        "evidence": str(data["evidence"]).strip(),
        "improvement": str(data["improvement"]).strip(),
    }


def _call_gemini(prompt: str, png_b64: str) -> dict:
    api_key = os.environ["GEMINI_API_KEY"].strip()
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    if os.getenv("GEMINI_USE_VERTEX", "").strip() == "1":
        url = f"https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:generateContent"
    else:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {"inlineData": {"mimeType": "image/png", "data": png_b64}},
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=60)
    if not resp.ok:
        raise RuntimeError(f"Gemini API error ({resp.status_code}): {resp.text}")
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return _extract_json(text)


def _call_openai(prompt: str, png_b64: str) -> dict:
    api_key = os.environ["OPENAI_API_KEY"]
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{png_b64}"}},
                ],
            }
        ],
    }
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json=payload,
        timeout=60,
    )
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"]
    return _extract_json(text)


def _call_ollama(prompt: str, png_b64: str) -> dict:
    host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "llava")
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1},
        "messages": [{"role": "user", "content": prompt, "images": [png_b64]}],
    }
    resp = requests.post(f"{host}/api/chat", json=payload, timeout=120)
    resp.raise_for_status()
    text = resp.json()["message"]["content"]
    return _extract_json(text)


def _judge_single(provider: str, prompt: str, png_b64: str) -> dict:
    if provider == "gemini":
        return _call_gemini(prompt, png_b64)
    if provider == "openai":
        return _call_openai(prompt, png_b64)
    if provider == "ollama":
        return _call_ollama(prompt, png_b64)
    raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")


def run_evaluation() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError("Manifest not found. Run `python -m tests.llm_judge.collector` first.")

    provider = _detect_provider()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    evaluations = []

    print(f"Running LLM-as-a-Judge using provider: {provider}\n")

    for view in manifest:
        png_b64 = base64.b64encode(Path(view["screenshot_path"]).read_bytes()).decode("ascii")
        html_excerpt = Path(view["html_path"]).read_text(encoding="utf-8")
        dim_results = {}

        for dim in RUBRIC_DIMENSIONS:
            prompt = build_dimension_prompt(view, dim, html_excerpt)
            verdict = _judge_single(provider, prompt, png_b64)
            dim_results[dim["id"]] = {
                "dimension_name": dim["name"],
                **verdict,
            }
            print(f"  [{view['id']}] {dim['name']}: {verdict['score']}/5")
            time.sleep(4.5)

        avg_score = round(sum(v["score"] for v in dim_results.values()) / len(dim_results), 2)
        evaluations.append(
            {
                "view_id": view["id"],
                "view_name": view["name"],
                "route": view["route"],
                "average_score": avg_score,
                "dimensions": dim_results,
            }
        )
        print(f"=> {view['name']} average: {avg_score}/5.0\n")

    overall_avg = round(sum(e["average_score"] for e in evaluations) / len(evaluations), 2)
    report_payload = {
        "provider": provider,
        "overall_average_score": overall_avg,
        "scale": "1-5",
        "views": evaluations,
    }
    RESULTS_JSON_PATH.write_text(json.dumps(report_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_markdown_summary(report_payload)
    print(f"Saved JSON report: {RESULTS_JSON_PATH}")
    print(f"Saved Markdown summary: {SUMMARY_MD_PATH}")


def _write_markdown_summary(report: dict) -> None:
    headers = ["View", "Route"] + [d["name"] for d in RUBRIC_DIMENSIONS] + ["Avg"]
    lines = [
        f"# LLM-as-a-Judge UI/UX Evaluation (`{report['provider']}`)",
        "",
        f"**Overall Mean Score:** {report['overall_average_score']} / 5.0",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for view in report["views"]:
        row = [view["view_name"], f"`{view['route']}`"]
        for d in RUBRIC_DIMENSIONS:
            row.append(f"{view['dimensions'][d['id']]['score']}/5")
        row.append(f"**{view['average_score']}**")
        lines.append("| " + " | ".join(row) + " |")

    lines.append("\n## Detailed Evidence & Recommendations\n")
    for view in report["views"]:
        lines.append(f"### {view['view_name']} (`{view['route']}`)")
        for d in RUBRIC_DIMENSIONS:
            item = view["dimensions"][d["id"]]
            lines.append(f"- **{d['name']} ({item['score']}/5):** {item['evidence']} *Recommendation:* {item['improvement']}")
        lines.append("")

    SUMMARY_MD_PATH.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run_evaluation()