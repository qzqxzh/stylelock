import json

def checklist_to_text(path):
    with open(path) as f:
        data = json.load(f)

    lines = []
    for section, items in data.items():
        heading = section.replace("_", " ").title()
        lines.append(f"{heading}:")
        lines.extend(f"  - {item}" for item in items)
        lines.append("")

    return "\n".join(lines).strip()