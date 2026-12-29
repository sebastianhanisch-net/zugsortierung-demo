"""Permalink (mit Prüfung der Werte) und Presets (Standardmuster aus dem Demo-Portfolio)."""

from dataclasses import dataclass

import streamlit as st

import zos_constants as C


def _wahrheit(text):
    """Wahrheitswert aus der Adresszeile; Unbekanntes wird abgelehnt."""
    if text.lower() in ("1", "true", "ja"):
        return True
    if text.lower() in ("0", "false", "nein"):
        return False
    raise ValueError(text)


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: object
    default: object
    lo: float | None = None
    hi: float | None = None
    optionen: tuple | None = None


SETTING_SPECS = {
    "stellung_select": SettingSpec("pos", str, "angriff", optionen=tuple(C.STELLUNGEN)),
    "tiefe_slider": SettingSpec("tiefe", int, C.TIEFE_STANDARD, C.TIEFE_MIN, C.TIEFE_MAX),
    "schlag_toggle": SettingSpec("schlag", _wahrheit, True),
    "killer_toggle": SettingSpec("killer", _wahrheit, True),
    "history_toggle": SettingSpec("history", _wahrheit, True),
    "tt_toggle": SettingSpec("tt", _wahrheit, False),
    "vertiefen_toggle": SettingSpec("vertiefen", _wahrheit, True),
}
PRESET_KEYS = {
    "stellung": "stellung_select", "tiefe": "tiefe_slider", "schlag": "schlag_toggle", "killer": "killer_toggle",
    "history": "history_toggle", "tt": "tt_toggle", "vertiefen": "vertiefen_toggle",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Grenzen begrenzt, Unbekanntes wird übergangen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.optionen is not None and value not in spec.optionen:
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler; ein Preset ohne Eintrag meint den Standardwert. Gespielte Züge beginnen neu."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)
    st.session_state.pop("zos_zuege", None)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
