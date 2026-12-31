from dataclasses import replace
import pytest
from latentbench.data import Example
from latentbench.protocol import make_manifest, validate_manifest, write_manifest


def examples():
    return [Example(str(i), "Name", "", "input_text", (), True, "first_name", "standard")
            for i in range(20)]


def test_manifest_is_reproducible_and_order_invariant():
    x = examples()
    m = make_manifest(x)
    assert m == make_manifest(x[::-1])
    a,b,c = map(set, validate_manifest(x, m))
    assert not (a&b or a&c or b&c)
    assert len(a|b|c) == 20


def test_changed_label_fails_manifest_validation():
    x = examples()
    m = make_manifest(x)
    x[0] = replace(x[0], gold="last_name")
    with pytest.raises(ValueError, match="dataset differs"):
        validate_manifest(x,m)


def test_overlap_rejected():
    x = examples()
    m = make_manifest(x)
    m["test"].append(m["train"][0])
    with pytest.raises(ValueError, match="overlap"):
        validate_manifest(x,m)


def test_manifest_cannot_be_overwritten(tmp_path):
    p = tmp_path / "manifest.json"
    m = make_manifest(examples())
    write_manifest(p,m)
    with pytest.raises(FileExistsError):
        write_manifest(p,m)
