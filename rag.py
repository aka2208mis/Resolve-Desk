from pathlib import Path

import chromadb

RULES_FILE = Path(__file__).parent / "policies" / "shop_rules.md"


def load_rule_book():
    """Cut the rules into cards and put them in a searchable box."""
    box = chromadb.EphemeralClient().get_or_create_collection("shop_rules")
    text = RULES_FILE.read_text(encoding="utf-8")
    for card in text.split("## ")[1:]:
        title = card.splitlines()[0].strip()
        box.upsert(ids=[title], documents=[card.strip()])
    return box


def find_rules(box, question, how_many=2):
    """Find the cards whose meaning is closest to the question."""
    found = box.query(query_texts=[question], n_results=how_many)
    return found["ids"][0], "\n\n".join(found["documents"][0])


if __name__ == "__main__":
    box = load_rule_book()
    for question in ["How long does shipping take?", "My toy is broken", "Can I pay with UPI?"]:
        titles, _ = find_rules(box, question)
        print(question, "->", titles)