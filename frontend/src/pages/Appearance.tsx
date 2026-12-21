/** Theme and light or dark mode. Saved in this browser. */
import { Check, Monitor, Moon, Sun } from "lucide-react";
import { Panel, Tabs } from "../components/ui";
import { Mark } from "../components/brand";
import { useApp } from "../lib/app";
import { Mode, THEMES } from "../theme";

const MODES: [Mode, string][] = [["light", "Light"], ["dark", "Dark"], ["system", "Same as this device"]];

export function Appearance() {
  const { t, theme, setTheme, mode, setMode, dark } = useApp();
  const Icon = mode === "system" ? Monitor : dark ? Moon : Sun;
  return (
    <>
      <Panel title="Light or dark" sub="Applies to every theme." acts={<Icon size={20} aria-hidden="true" />}>
        <Tabs label="Light or dark" items={MODES} value={mode} onChange={setMode} />
      </Panel>
      <Panel title="Theme" sub="Changes the whole application: navigation, buttons, tables, forms, charts and messages. Staff, AI, waiting and urgent keep the same colours.">
        <div className="grid themes" role="radiogroup" aria-label={t("Theme")}>
          {THEMES.map((x) => (
            <label key={x.id} className="themecard">
              <input type="radio" name="theme" value={x.id} checked={theme === x.id} onChange={() => setTheme(x.id)} />
              <span className={dark ? "preview dark" : "preview"} data-theme={x.id} aria-hidden="true">
                <span className="pv-rail"><Mark size={18} /><i className="on" /><i /><i /><i /></span>
                <span className="pv-main">
                  <span className="pv-row"><b>Aa</b><span style={{ color: "var(--ink-3)" }}>{t("Overview")}</span><span className="pv-btn end">{t("Save")}</span></span>
                  <span className="pv-card">{[35, 52, 44, 70, 58, 84, 76].map((h, i) => <i key={i} style={{ height: `${h}%`, background: i > 4 ? "var(--h5)" : "var(--h3)" }} />)}</span>
                  <span className="pv-row"><span className="badge ai">{t("AI")}</span><span className="badge ok">{t("Staff")}</span><span className="badge warn">{t("Waiting")}</span></span>
                </span>
              </span>
              <span className="row"><span><b className="b" style={{ display: "block" }}>{t(x.name)}</b><span className="small mut">{t(x.note)}</span></span>{theme === x.id && <span className="end"><Check size={18} aria-hidden="true" /></span>}</span>
            </label>
          ))}
        </div>
      </Panel>
    </>
  );
}
