from datetime import datetime

def beautify_paper_metadata(meta: dict) -> str:
    # ---- helpers ----
    def norm_date(d):
        if not d: return ""
        # accept '19 Jul 2023', '2023-07-19', '19 July 2023', etc.
        for fmt in ("%d %b %Y", "%Y-%m-%d", "%d %B %Y", "%d %b %y", "%d/%m/%Y"):
            try:
                dt = datetime.strptime(d, fmt)
                return dt.strftime("%-d %B %Y") if hasattr(dt, "strftime") else d
            except Exception:
                continue
        return d  # fallback, keep as-is

    title = meta.get("Title") or meta.get("title") or "Untitled"
    authors = meta.get("Author") or meta.get("Authors") or "Unknown"
    publisher = meta.get("Publisher") or "—"
    date_pub = norm_date(meta.get("DateCreated") or meta.get("Published") or meta.get("Date") or "")
    language = meta.get("Language") or "—"
    pages = meta.get("PageCount") or meta.get("pages") or "—"
    tone = meta.get("SentimentTone") or "—"
    summary = meta.get("Summary") or meta.get("summary") or []

    # Optional enrichments (safe defaults)
    model_scale = meta.get("ModelScaleRange") or meta.get("Model Scale Range") or ""
    category = meta.get("Category") or "AI Research / Language Models"
    keywords = meta.get("Keywords") or ["Large Language Model", "RLHF", "AI Safety", "Open Source"]

    # Build markdown
    lines = []
    lines.append(f"## 📘 {title}\n")
    lines.append(f"**Authors:** {authors}  ")
    lines.append(f"**Publisher:** {publisher}  ")
    if date_pub: lines.append(f"**Date Published:** {date_pub}  ")
    lines.append(f"**Language:** {language}  ")
    lines.append(f"**Page Count:** {pages}  ")
    lines.append(f"**Sentiment Tone:** {tone}  \n")
    lines.append("---\n")
    lines.append("### 🔍 Overview")
    if summary:
        # First bullet as a short paragraph, rest as bullets below
        lines.append(summary[0])
    else:
        lines.append("_No overview provided._")
    lines.append("\n### 🧩 Key Highlights")
    if summary:
        for s in summary[1:]:
            lines.append(f"- {s}")
    else:
        lines.append("- _No highlights provided._")

    lines.append("\n### 🧠 Additional Enhancements for Metadata Presentation")
    if keywords:
        lines.append(f"- **Keywords:** `{keywords}`")
    if model_scale:
        lines.append(f"- **Model Scale Range:** {model_scale}")
    if category:
        lines.append(f"- **Category:** {category}")
    # Abstract: compress first 2 summary points if available
    abstract = ""
    if summary:
        first = summary[0].rstrip(".")
        second = (summary[1] if len(summary) > 1 else "").rstrip(".")
        abstract = f"{first}. {second}.".strip()
    if abstract:
        lines.append("- **Abstract Summary:**  \n  > " + abstract)

    return "\n".join(lines)
