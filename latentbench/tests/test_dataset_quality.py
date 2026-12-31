import csv
import json
import pytest
from latentbench.data import build_with_report, load_gold
from latentbench.annotate import draw_audit_sheet, agreement, cohen_kappa


def record(h, description=""):
    return dict(board="a", form_hash=h, fields=[dict(
        api_name="question_1", label="Name", description=description,
        type="input_text", options=[], required=True)])


def gold_file(tmp_path, labels):
    p = tmp_path / "gold.jsonl"
    p.write_text("".join(json.dumps(dict(board="a", form_hash=h, fi=0,
                                         label="Name", gold=g))+"\n"
                         for h,g in labels))
    return p


def test_conflicting_duplicates_are_quarantined(tmp_path):
    p = gold_file(tmp_path, [("x","first_name"),("y","last_name")])
    x,r = build_with_report([record("x"),record("y")], p)
    assert not x and r["conflicting_groups"] == 1


def test_description_distinguishes_fields(tmp_path):
    p = gold_file(tmp_path, [("x","first_name"),("y","last_name")])
    x,r = build_with_report([record("x","Given"),record("y","Family")], p)
    assert len(x) == 2 and not r["conflicting_groups"]


def test_missing_and_unused_labels_reported(tmp_path):
    p = gold_file(tmp_path, [("x","first_name")])
    x,r = build_with_report([record("y")], p)
    assert not x and r["missing_custom_labels"] == r["unused_gold_labels"] == 1


def test_duplicate_gold_identity_rejected(tmp_path):
    p = gold_file(tmp_path, [("x","first_name"),("x","first_name")])
    with pytest.raises(ValueError, match="duplicate"):
        load_gold(p)


def test_blinded_audit_context_and_disagreement(tmp_path):
    p = gold_file(tmp_path, [("x","first_name")])
    sheet = draw_audit_sheet(p,tmp_path/"audit.csv", records=[record("x","Given")])
    with sheet.open() as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        keys = reader.fieldnames
    assert rows[0]["description"] == "Given"
    assert rows[0]["annotator2_type"] == "" and "gold" not in keys
    rows[0]["annotator2_type"] = "last_name"
    with sheet.open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)
    result = agreement(p,sheet)
    assert result["raw_agreement"] == 0
    assert result["disagreements"][0]["fi"] == 0


def test_degenerate_kappa_is_undefined():
    assert cohen_kappa(["first_name"],["first_name"]) is None
