"""Publishes the statements about Colossus that the app may show, each with its source and date.

    python -m colossus.facts        (from pipeline/models)

Reads MAD_RAW/colossus/facts_research.json, the checked list of the research, and writes public/data/colossus/facts.json.
Rules: say who said it and when; mark claims as claims; give both sides of a dispute the same room; praise and accuse nobody.
"""
import json
import re

from . import plan  # puts the pipeline on the path
from common import OUT

# Statements that read differently here than in the research notes, because this file names no product
WORDS = {
    "corp_anthropic": "Anthropic agreed in May 2026 to pay SpaceX $1.25 billion a month for about 325,000 chips at Colossus 1 and Colossus 2. Anthropic also makes the AI model that drafted this text.",
    "corp_customers": "SpaceX rents computing time to other companies as well as using it for its own AI models. Customers named in 2026 include Anthropic, Google and Reflection AI.",
    "comp_what": "Colossus trains and runs the company's AI models. Thousands of graphics chips work on one problem at the same time, joined by a very fast network.",
}

TOPICS = {
    "sites": "The places", "build": "How it was built", "compute": "The computers", "power": "Electricity", "turbines": "Gas turbines", "water": "Water and cooling", "air": "Air",
    "community": "Neighbors and decisions", "money_jobs": "Money and jobs", "corporate": "The company", "rhythm": "Day and night", "connections": "Connections", "sky": "The sky",
}

# What is disputed, in as many words for one side as for the other. Every sentence stands on the facts named with it.
DEBATE = [
    {
        "title": "Turbines and air",
        "sides": [
            {"who": "The NAACP", "text": "It alleges that the Southaven turbines ran without the air permits that federal law requires, close to homes, schools and churches.", "facts": ["air_suit", "com_schools"]},
            {"who": "The company", "text": "It says that temporary, mobile units need no such permits, that each has emission controls, and that monitors show no rise in pollution.", "facts": ["air_suit", "air_company_view"]},
        ],
        "open": "On October 30, 2026, a federal judge let the lawsuit go ahead. The case is not decided.",
        "facts": ["air_ruling"],
    },
    {
        "title": "Noise",
        "sides": [
            {"who": "Neighbors", "text": "Residents in Southaven have sued over what they call near-constant noise from the turbines.", "facts": ["com_noise"]},
            {"who": "The company", "text": "It is fighting the lawsuits. A wall 64 feet tall is planned at the plant to block noise.", "facts": ["com_noise", "com_wall"]},
        ],
        "open": "Southaven's mayor calls the noise a legitimate concern. He expects the wall to work by the end of January 2027.",
        "facts": ["com_noise", "com_wall"],
    },
    {
        "title": "Growth",
        "sides": [
            {"who": "Supporters", "text": "Memphis's mayor points to $54 million in city and county taxes in 2026. Southaven's mayor expects about 1,000 permanent jobs.", "facts": ["money_taxes", "money_mississippi"]},
            {"who": "Those for a pause", "text": "Six of twelve Memphis council members voted to halt new data centers for 18 months. The county commission backed a pause, 9 to 3.", "facts": ["com_council", "com_county"]},
        ],
        "open": "The 18-month halt failed on a tie. The county's final vote is expected in mid-January 2027.",
        "facts": ["com_council", "com_county"],
    },
]


def main():
    d = json.loads(plan.FILE.with_name("facts_research.json").read_text())
    ids = {f["id"] for f in d["facts"]}
    for t in DEBATE:
        used = [i for s in t["sides"] for i in s["facts"]] + t["facts"]
        assert ids.issuperset(used), used
        n = [len(s["text"].split()) for s in t["sides"]]
        assert max(n) - min(n) <= 4, (t["title"], n)
    facts = []
    for f in d["facts"]:
        row = {"id": f["id"], "topic": f["category"], "text": WORDS.get(f["id"], f["text"]), "status": f["status"], "date": f["date"], "source": f["source_name"], "url": f["source_url"]}
        if f.get("site"):
            row["site"] = f["site"]
        if f.get("also"):
            row["also"] = f["also"]
        facts.append(row)
    series = {}
    for k, s in d["series"].items():
        series[k] = {a: s[a] for a in ("label", "columns", "data", "projected", "running_said_by_mayor", "note", "licence", "status") if a in s}
        if s.get("source_url"):
            series[k]["url"] = s["source_url"]
    out = {
        "asOf": d["meta"]["as_of"],
        "names": d["meta"]["names"],
        "note": "Everything here was true, or said, on the date shown with it. The subject changes monthly.",
        "status": d["meta"]["status_meaning"],
        "topics": TOPICS,
        "facts": facts,
        "debate": DEBATE,
        "timeline": [{"date": t["date"], "text": t["text"], "status": t["status"], "topic": {"milestone": "sites", "money": "money_jobs"}.get(t["category"], t["category"]), "url": t["source_url"]} for t in d["timeline"]],
        "series": series,
    }
    path = OUT / "colossus" / "facts.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    text = path.read_text()
    named = re.findall(r"Grok|Claude|ChatGPT|Gemini|GPT-\d|Llama", text)
    assert not named, named
    assert "\u2014" not in text and "\u2013" not in text
    print(path, len(text) // 1000, "KB", len(facts), "facts")


if __name__ == "__main__":
    main()
