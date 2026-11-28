from suva.gist import division_angle


def test_a_direct_angle_stays_direct_only_in_a_social_division_or_a_criminal_ruling_with_the_atsg() -> None:
    def angle(case: str, laws: dict[str, int]) -> str:
        return division_angle({"case": case, "laws_cited": laws}, "direct")

    assert angle("8C_1/2026", {}) == "direct"
    assert angle("9C_1/2026", {}) == "direct"
    assert angle("6B_1/2026", {"ATSG": 1}) == "direct"
    assert angle("6B_1/2026", {"StGB": 1}) == "indirect"
    assert angle("1C_1/2026", {"ATSG": 1}) == "indirect"
    assert angle("12T_1/2026", {}) == "indirect"
    assert division_angle({"case": "4A_1/2026", "laws_cited": {}}, "none") == "none"
