import pytest
from tman.suggest import complete, damerau_levenshtein, suggest


def test_complete_sorted_unique_and_limited():
    assert [c.command for c in complete("doc", ("docker-compose", "docker", "doc", "docker"), limit=2)] == ["doc", "docker"]
    assert complete("", ("tar",)) == ()
    assert complete("../", ("tar",)) == ()
    assert complete("x", ("x",), limit=0) == ()


@pytest.mark.parametrize("left,right,distance", [("gti", "git", 1), ("ca", "abc", 2), ("", "git", 3), ("tar", "tar", 0), ("abc", "xyz", 3)])
def test_true_damerau(left, right, distance):
    assert damerau_levenshtein(left, right) == distance
    assert damerau_levenshtein(right, left) == distance


def test_suggest_transposition_distance_tie_and_limits():
    result = suggest("gti", ("git", "gtr", "gt", "abcdef", "git"))
    assert result[0].command == "git"
    assert all(x.distance <= 2 for x in result)
    assert list(result) == sorted(result, key=lambda x: (x.distance, x.command))
    assert "git" not in [x.command for x in suggest("git", ("git", "gti"))]
    assert len(suggest("x", ("a", "b", "c"), limit=1)) == 1
    assert suggest("x", ("a",), max_distance=-1) == ()
