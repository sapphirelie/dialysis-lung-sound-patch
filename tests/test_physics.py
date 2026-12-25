"""用已知答案檢查模擬程式。執行：python -m pytest -q"""
import sys
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).parents[1] / d) for d in ("src", "cad")]
import alarm, coupling, heart_lung as hl, vortex


def test_perfect_contact_matches_two_media_formula():
    z1, z3 = coupling.Z_TISSUE, coupling.Z_PVDF
    assert np.isclose(coupling.transmission(500, 0, coupling.Z_AIR, coupling.C_AIR), 4 * z1 * z3 / (z1 + z3) ** 2)


def test_gap_loss_grows_with_frequency_and_thickness():
    f = np.array([50, 350, 1000])
    a, b = coupling.loss_db(f, 100e-6), coupling.loss_db(f, 300e-6)
    assert np.all(np.diff(a) < 0) and np.all(b < a) and np.all(a < 0)


def test_lens_steps_are_quarter_wave():
    assert np.allclose(np.degrees(vortex.lens_phase(vortex.DESIGN)), [0, 90, 180, 270], atol=1.5)


def test_vortex_center_is_dark():
    src = vortex.sources(.4e-3)
    c, off = vortex.field(vortex.DESIGN, np.array([[0, 0, 0], [.69e-3, 0, 0]]), src)
    assert c < .03 * off


def test_nlms_removes_a_pure_echo():
    rng = np.random.default_rng(0)
    x = rng.standard_normal(20000)
    d = np.convolve(x, [0, 0, .8, -.3])[:len(x)]
    e = hl.nlms(d, x, taps=16, mu=.5, reg=.01)
    assert np.mean(e[-5000:] ** 2) < 1e-4 * np.mean(d ** 2)


def test_crackle_has_the_requested_first_deflection():
    for kind, (idw, tcd) in hl.CRACKLES.items():
        s = hl.crackle(kind)
        first = (np.flatnonzero(np.diff(np.sign(s[1:])))[0] + 1.5) / hl.FS      # 過零點在兩個取樣之間
        assert abs(first - idw) <= .5 / hl.FS and len(s) == int(np.ceil(tcd * hl.FS))


def test_random_crackles_stay_between_fine_and_coarse():
    rng = np.random.default_rng(0)
    idw, tcd = np.array([hl.random_shape(rng) for _ in range(500)]).T
    assert .4e-3 < idw.min() and idw.max() < 1.75e-3 and 2.8e-3 < tcd.min() and tcd.max() < 11.6e-3


def test_score_counts():
    ev = np.array([1000, 5000, 9000])
    assert hl.score(np.array([1016, 5010, 20000]), ev).tolist() == [2, 1, 1]


def test_lust_numbers_and_bayes():
    a = alarm.auscultation()
    assert abs(a["sensitivity"] - .294) < .002 and abs(a["ppv"] - .91) < .002
    assert abs(alarm.ppv(.44) - .876) < .001


def test_alarm_rule_counts_by_hand():
    x = np.zeros((1, 30), bool)
    x[0, [3, 4, 5]] = True
    assert alarm.alarms(x, 3, 5)[0] == 1 and alarm.alarms(x, 4, 6)[0] == 0


def test_markov_errors_keep_the_mean_rate():
    x = alarm.errors(np.random.default_rng(1), (4000, 240), .05, .5)
    assert abs(x.mean() - .05) < .002


def test_cad_parts_do_not_overlap():
    import patch
    assert patch.interference(patch.parts()) == {}
