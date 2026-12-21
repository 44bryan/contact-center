"""Six MICEI theme token sets with a WCAG 2.2 contrast check.

Run: python themes.py   (writes themes.json, prints every failing pair)
"""
import json
import pathlib

# Meaning colours are shared so that staff, AI, waiting and urgent never change sense between themes.
LIGHT_MEANING = dict(ai="#1D4ED8", ai_soft="#E4ECFD", wait="#7F4700", wait_soft="#FBEBD0",
                     urgent="#A3241B", urgent_soft="#FBE3E0", success="#0B5F59", success_soft="#DFF1EE")
DARK_MEANING = dict(ai="#B0C8FC", ai_soft="#1A2F5C", wait="#F0BE73", wait_soft="#3D2C10",
                    urgent="#FFB0A6", urgent_soft="#43201D", success="#7FD8CB", success_soft="#123D42")


def theme(canvas, surface, ink, ink2, primary, on_primary, accent, nav, nav_ink, control, focus, meaning, **extra):
    return dict(canvas=canvas, surface=surface, ink=ink, ink2=ink2, primary=primary, on_primary=on_primary,
                accent=accent, nav=nav, nav_ink=nav_ink, control=control, focus=focus, **meaning, **extra)


THEMES = {
    "Clinical Teal": theme("#F1F5F9", "#FFFFFF", "#0F172A", "#475569", "#0F766E", "#FFFFFF", "#0D9488",
                           "#102A43", "#C3D0DE", "#7F8EA3", "#2563EB", LIGHT_MEANING,
                           accent_decor="#14B8A6"),
    "Enterprise Blue": theme("#EFF6FF", "#FFFFFF", "#0F172A", "#475569", "#1D4ED8", "#FFFFFF", "#0284C7",
                             "#172554", "#C7D2FE", "#7587A8", "#1D4ED8", LIGHT_MEANING,
                             accent_decor="#38BDF8"),
    "Midnight Command": theme("#0B1120", "#1E293B", "#F1F5F9", "#B6C4D3", "#38BDF8", "#0B1120", "#2DD4BF",
                              "#070B16", "#C3D0DE", "#7388A6", "#FBBF24", DARK_MEANING),
    "Royal Indigo": theme("#EEF2FF", "#FFFFFF", "#111033", "#474569", "#4338CA", "#FFFFFF", "#6366F1",
                          "#1E1B4B", "#C7D2FE", "#7E7CA6", "#4338CA", LIGHT_MEANING),
    "Executive Graphite": theme("#F4F4F5", "#FFFFFF", "#18181B", "#52525B", "#18181B", "#FFFFFF", "#0891B2",
                                "#27272A", "#D4D4D8", "#80808A", "#0E7490", LIGHT_MEANING),
    "High Contrast": theme("#FFFFFF", "#FFFFFF", "#000000", "#1A1A1A", "#003A8C", "#FFFFFF", "#005A52",
                           "#000000", "#FFFFFF", "#000000", "#B35C00", LIGHT_MEANING),
}

# Dark treatment per theme: (canvas, surface, primary, accent, nav)
DARK = {
    "Clinical Teal": ("#0B1A2B", "#12263A", "#3CC4B4", "#2DD4BF", "#081421"),
    "Enterprise Blue": ("#0A1228", "#131F3D", "#7CB0FF", "#38BDF8", "#070D1F"),
    "Royal Indigo": ("#100F2A", "#1B1942", "#A5B4FC", "#818CF8", "#0B0A20"),
    "Executive Graphite": ("#0F0F11", "#1C1C1F", "#E4E4E7", "#22D3EE", "#09090B"),
}
for _name, (_canvas, _surface, _primary, _accent, _nav) in DARK.items():
    THEMES[f"{_name} (dark)"] = theme(_canvas, _surface, "#EEF2F7", "#B6C4D3", _primary, "#08121C", _accent,
                                      _nav, "#C3D0DE", "#7388A6", "#FBBF24", DARK_MEANING)
THEMES["High Contrast (dark)"] = theme("#000000", "#000000", "#FFFFFF", "#F2F2F2", "#8FC2FF", "#000000", "#5EEAD4",
                                       "#000000", "#FFFFFF", "#FFFFFF", "#FFD60A", DARK_MEANING)
THEMES["Midnight Command (light)"] = theme("#F0F4FA", "#FFFFFF", "#0B1120", "#47556D", "#0369A1", "#FFFFFF", "#0F766E",
                                           "#0B1120", "#C3D0DE", "#7587A8", "#0369A1", LIGHT_MEANING)

# (foreground, background, minimum ratio)
PAIRS = [("ink", "surface", 4.5), ("ink", "canvas", 4.5), ("ink2", "surface", 4.5), ("ink2", "canvas", 4.5),
         ("on_primary", "primary", 4.5), ("primary", "surface", 4.5), ("nav_ink", "nav", 4.5),
         ("control", "surface", 3), ("focus", "surface", 3), ("focus", "canvas", 3), ("accent", "surface", 3),
         *[(k, f"{k}_soft", 4.5) for k in ("ai", "wait", "urgent", "success")],
         *[(k, "surface", 4.5) for k in ("ai", "wait", "urgent", "success")]]


def luminance(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def main():
    pathlib.Path(__file__).with_name("themes.json").write_text(json.dumps(THEMES, indent=2), encoding="utf-8")
    for name, t in THEMES.items():
        failed = [f"{f} on {b} {ratio(t[f], t[b]):.2f} < {m}" for f, b, m in PAIRS if ratio(t[f], t[b]) < m]
        print(f"{name}: {len(PAIRS) - len(failed)}/{len(PAIRS)} pass", *failed, sep="\n  ")


if __name__ == "__main__":
    assert round(ratio("#000000", "#FFFFFF")) == 21
    main()
