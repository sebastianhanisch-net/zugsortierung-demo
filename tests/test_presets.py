"""Presets: vollständig, Werte gültig, Voreinstellung = Standardwerte."""

import pytest

import zos_constants as C
import zos_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen():
    for preset in C.PRESETS.values():
        assert preset["stellung"] in C.STELLUNGEN and C.TIEFE_MIN <= preset["tiefe"] <= C.TIEFE_MAX
        assert all(isinstance(preset[k], bool) for k in ("schlag", "killer", "history", "tt", "vertiefen"))


def test_voreinstellung_gleich_standardwerte():
    erstes = next(iter(C.PRESETS.values()))
    assert all(erstes[k] == P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items())


def test_setting_specs_decken_alle_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_sind_verschieden():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


@pytest.mark.parametrize("schalter", ["schlag_toggle", "killer_toggle", "history_toggle", "tt_toggle", "vertiefen_toggle"])
def test_wahrheitswerte_aus_der_adresszeile(schalter):
    caster = P.SETTING_SPECS[schalter].caster
    assert [caster(t) for t in ("True", "false", "1", "0")] == [True, False, True, False]
    with pytest.raises(ValueError):
        caster("vielleicht")
